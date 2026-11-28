from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from decimal import Decimal
from .models import Caisse, SessionCaisse, Vente, LigneVente, RetourVente, RecuVente
from .forms import SessionCaisseForm, VenteForm, RetourVenteForm
from produits.models import Produit
from clients.models import Client
from paiements.models import Paiement, ModePaiement
from stocks.models import Stock


@login_required
@permission_required("ventes.add_vente")
def point_de_vente(request):
    """Interface Point de Vente (POS)"""
    # Vérifier si l'utilisateur a une session de caisse ouverte
    session = SessionCaisse.objects.filter(
        caissier=request.user, statut="ouverte"
    ).first()

    if not session:
        messages.warning(request, "Vous devez ouvrir une session de caisse.")
        return redirect("ventes:ouvrir_caisse")

    # Récupérer ou créer une vente en cours
    vente_en_cours = Vente.objects.filter(
        session_caisse=session, statut="en_cours"
    ).first()

    if not vente_en_cours:
        vente_en_cours = Vente.objects.create(
            session_caisse=session, caissier=request.user, statut="en_cours"
        )

    # Modes de paiement
    modes_paiement = ModePaiement.objects.filter(actif=True).order_by("ordre")

    context = {
        "session": session,
        "vente": vente_en_cours,
        "lignes": vente_en_cours.lignes.select_related("produit").all(),
        "modes_paiement": modes_paiement,
    }

    return render(request, "ventes/point_de_vente.html", context)


@login_required
@permission_required("ventes.add_sessioncaisse")
def ouvrir_caisse(request):
    """Ouvrir une session de caisse"""
    # Vérifier si l'utilisateur a déjà une session ouverte
    session_existante = SessionCaisse.objects.filter(
        caissier=request.user, statut="ouverte"
    ).first()

    if session_existante:
        messages.info(request, "Vous avez déjà une session de caisse ouverte.")
        return redirect("ventes:pos")

    if request.method == "POST":
        form = SessionCaisseForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.caissier = request.user
            session.statut = "ouverte"
            session.save()

            # Mettre à jour la caisse
            caisse = session.caisse
            caisse.statut = "ouverte"
            caisse.caissier_actuel = request.user
            caisse.date_ouverture = timezone.now()
            caisse.montant_actuel = session.montant_ouverture
            caisse.save()

            messages.success(
                request, f"Session de caisse {session.numero_session} ouverte."
            )
            return redirect("ventes:pos")
    else:
        form = SessionCaisseForm()

    return render(request, "ventes/ouvrir_caisse.html", {"form": form})


@login_required
@permission_required("ventes.change_sessioncaisse")
def fermer_caisse(request):
    """Fermer la session de caisse"""
    session = get_object_or_404(SessionCaisse, caissier=request.user, statut="ouverte")

    if request.method == "POST":
        montant_reel = Decimal(request.POST.get("montant_reel", 0))
        notes = request.POST.get("notes", "")

        # Calculer les montants
        session.montant_theorique = (
            session.montant_ouverture + session.montant_total_ventes
        )
        session.montant_reel = montant_reel
        session.ecart = session.montant_reel - session.montant_theorique
        session.statut = "fermee"
        session.date_fermeture = timezone.now()
        session.notes_fermeture = notes
        session.save()

        # Mettre à jour la caisse
        caisse = session.caisse
        caisse.statut = "fermee"
        caisse.caissier_actuel = None
        caisse.date_fermeture = timezone.now()
        caisse.montant_actuel = montant_reel
        caisse.save()

        messages.success(
            request,
            f"Session {session.numero_session} fermée. Écart: {session.ecart}HTG",
        )
        return redirect("ventes:rapport_session", pk=session.pk)

    # Calculer les statistiques de la session
    stats = {
        "montant_theorique": session.montant_ouverture + session.montant_total_ventes,
        "nombre_ventes": session.nombre_ventes,
    }

    return render(
        request, "ventes/fermer_caisse.html", {"session": session, "stats": stats}
    )


@login_required
def ajouter_produit_vente(request):
    """Ajouter un produit à la vente en cours (AJAX)"""
    if request.method == "POST":
        session = SessionCaisse.objects.filter(
            caissier=request.user, statut="ouverte"
        ).first()

        if not session:
            return JsonResponse({"error": "Aucune session ouverte"}, status=400)

        vente = Vente.objects.filter(session_caisse=session, statut="en_cours").first()

        code = request.POST.get("code")  # code-barres ou référence
        quantite = int(request.POST.get("quantite", 1))

        try:
            # Rechercher le produit
            produit = Produit.objects.filter(
                Q(code_barre=code) | Q(reference=code) | Q(sku=code), actif=True
            ).first()

            if not produit:
                return JsonResponse({"error": "Produit non trouvé"}, status=404)

            # Vérifier le stock
            stock_total = sum(s.quantite_disponible for s in produit.stocks.all())
            if stock_total < quantite:
                return JsonResponse(
                    {"error": f"Stock insuffisant. Disponible: {stock_total}"},
                    status=400,
                )

            # Ajouter ou mettre à jour la ligne
            ligne, created = LigneVente.objects.get_or_create(
                vente=vente,
                produit=produit,
                defaults={
                    "quantite": quantite,
                    "prix_unitaire": produit.prix_vente,
                    "taux_tva": produit.tva,
                },
            )

            if not created:
                ligne.quantite += quantite
                ligne.save()

            # Recalculer les montants
            vente.calculer_montants()
            vente.save()

            return JsonResponse(
                {
                    "success": True,
                    "ligne": {
                        "id": ligne.id,
                        "produit": produit.nom,
                        "quantite": ligne.quantite,
                        "prix_unitaire": float(ligne.prix_unitaire),
                        "montant_total": float(ligne.montant_total),
                    },
                    "vente": {
                        "montant_ttc": float(vente.montant_ttc),
                        "nombre_articles": vente.lignes.count(),
                    },
                }
            )

        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Méthode non autorisée"}, status=405)


@login_required
def supprimer_ligne_vente(request, pk):
    """Supprimer une ligne de vente"""
    ligne = get_object_or_404(LigneVente, pk=pk, vente__caissier=request.user)
    vente = ligne.vente

    ligne.delete()

    vente.calculer_montants()
    vente.save()

    return JsonResponse({"success": True, "montant_ttc": float(vente.montant_ttc)})




@login_required
def modifier_ligne_vente(request, pk):
    """Modifier une ligne de vente (quantité ou prix)"""

    if request.method == "POST":
        ligne = get_object_or_404(
            LigneVente,
            pk=pk,
            vente__caissier=request.user
        )

        # récupérer les données envoyées
        quantite = request.POST.get("quantite")
        prix_unitaire = request.POST.get("prix_unitaire")

        # mise à jour
        if quantite:
            ligne.quantite = int(quantite)

        if prix_unitaire:
            ligne.prix_unitaire = float(prix_unitaire)

        ligne.save()

        # recalcul de la vente
        vente = ligne.vente
        vente.calculer_montants()
        vente.save()

        return JsonResponse({
            "success": True,
            "montant_ttc": float(vente.montant_ttc),
            "quantite": ligne.quantite,
            "prix_unitaire": float(ligne.prix_unitaire),
        })

    return JsonResponse({"success": False}, status=400)

@login_required
def valider_vente(request):
    """Valider une vente et enregistrer le paiement"""
    if request.method == "POST":
        session = SessionCaisse.objects.filter(
            caissier=request.user, statut="ouverte"
        ).first()

        vente = Vente.objects.filter(session_caisse=session, statut="en_cours").first()

        if not vente or not vente.lignes.exists():
            messages.error(request, "Aucun article dans la vente.")
            return redirect("ventes:pos")

        # Récupérer les informations de paiement
        mode_paiement_id = request.POST.get("mode_paiement")
        montant_recu = Decimal(request.POST.get("montant_recu", 0))
        client_id = request.POST.get("client_id")

        try:
            # Finaliser la vente
            vente.statut = "validee"
            vente.montant_paye = montant_recu
            vente.monnaie_rendue = montant_recu - vente.montant_ttc

            if client_id:
                vente.client_id = client_id

            vente.save()

            # Créer le paiement
            mode_paiement = ModePaiement.objects.get(pk=mode_paiement_id)
            paiement = Paiement.objects.create(
                vente=vente,
                mode_paiement=mode_paiement,
                montant=vente.montant_ttc,
                montant_recu=montant_recu,
                monnaie_rendue=vente.monnaie_rendue,
                statut="valide",
                traite_par=request.user,
            )

            # Déduire le stock
            for ligne in vente.lignes.all():
                stocks = ligne.produit.stocks.filter(quantite_disponible__gt=0)
                quantite_restante = ligne.quantite

                for stock in stocks:
                    if quantite_restante <= 0:
                        break

                    quantite_deduite = min(stock.quantite_disponible, quantite_restante)
                    stock.quantite_disponible -= quantite_deduite
                    stock.save()

                    # Créer un mouvement de stock
                    from stocks.models import MouvementStock

                    MouvementStock.objects.create(
                        stock=stock,
                        type_mouvement="sortie",
                        quantite=quantite_deduite,
                        quantite_avant=stock.quantite_disponible + quantite_deduite,
                        quantite_apres=stock.quantite_disponible,
                        motif=f"Vente {vente.numero_vente}",
                        reference_document=vente.numero_vente,
                        utilisateur=request.user,
                    )

                    quantite_restante -= quantite_deduite

            # Mettre à jour la session
            session.nombre_ventes += 1
            session.montant_total_ventes += vente.montant_ttc
            session.save()

            # Générer le reçu
            generer_recu(vente)

            messages.success(
                request, f"Vente {vente.numero_vente} enregistrée avec succès."
            )
            return redirect("ventes:imprimer_recu", pk=vente.pk)

        except Exception as e:
            messages.error(request, f"Erreur lors de la validation: {str(e)}")
            return redirect("ventes:pos")

    return redirect("ventes:pos")


def generer_recu(vente):
    """Générer le reçu de vente"""
    from django.template.loader import render_to_string

    contenu_html = render_to_string("ventes/recu_template.html", {"vente": vente})

    recu = RecuVente.objects.create(
        vente=vente, numero_recu=f"R{vente.numero_vente}", contenu_html=contenu_html
    )

    return recu


@login_required
def appliquer_coupon(request):
    if request.method == "POST":
        code = request.POST.get("code")
        vente_id = request.POST.get("vente_id")

        # logique simple (à adapter)
        return JsonResponse({
            "success": True,
            "message": "Coupon appliqué"
        })

    return JsonResponse({"success": False}, status=400)
@login_required
def imprimer_recu(request, pk):
    """Imprimer le reçu"""
    vente = get_object_or_404(Vente, pk=pk)
    recu = vente.recu

    return HttpResponse(recu.contenu_html)


@login_required
def liste_ventes(request):
    """Liste des ventes"""
    ventes = Vente.objects.select_related("client", "caissier").exclude(
        statut="en_cours"
    )

    # Filtres
    date_debut = request.GET.get("date_debut")
    if date_debut:
        ventes = ventes.filter(date_vente__date__gte=date_debut)

    date_fin = request.GET.get("date_fin")
    if date_fin:
        ventes = ventes.filter(date_vente__date__lte=date_fin)

    statut = request.GET.get("statut")
    if statut:
        ventes = ventes.filter(statut=statut)

    # Pagination
    paginator = Paginator(ventes.order_by("-date_vente"), 50)
    page = request.GET.get("page")
    ventes_page = paginator.get_page(page)

    context = {
        "ventes": ventes_page,
        "total_ventes": ventes.count(),
        "ca_total": ventes.aggregate(total=Sum("montant_ttc"))["total"] or 0,
    }

    return render(request, "ventes/liste.html", context)


@login_required
def detail_vente(request, pk):
    """Détail d'une vente"""
    vente = get_object_or_404(
        Vente.objects.prefetch_related("lignes__produit", "paiements"), pk=pk
    )

    context = {"vente": vente}
    return render(request, "ventes/detail.html", context)


@login_required
def rapport_session(request, pk):
    """Rapport de session de caisse"""
    session = get_object_or_404(SessionCaisse, pk=pk)

    ventes = session.ventes.filter(statut="validee")

    context = {
        "session": session,
        "ventes": ventes,
    }

    return render(request, "ventes/rapport_session.html", context)
