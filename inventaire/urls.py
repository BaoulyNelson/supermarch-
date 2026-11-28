from django.urls import path
from . import views

app_name = 'inventaire'

urlpatterns = [

    # ── Inventaires ──────────────────────────────────────────
    path('',                        views.liste_inventaires,  name='liste'),
    path('creer/',                  views.creer_inventaire,   name='creer'),
    path('<int:pk>/',               views.detail_inventaire,  name='detail'),
    path('<int:pk>/modifier/',      views.update_inventaire,  name='update'),
    path('<int:pk>/demarrer/',      views.demarrer_inventaire, name='demarrer'),
    path('<int:pk>/terminer/',      views.terminer_inventaire, name='terminer'),
    path('<int:pk>/valider/',       views.valider_inventaire,  name='valider'),

    # ── Lignes d'inventaire ──────────────────────────────────
    path('ligne/<int:pk>/compter/', views.compter_ligne,   name='compter_ligne'),
    path('ligne/<int:pk>/verifier/',views.verifier_ligne,  name='verifier_ligne'),

    # ── Ajustements de stock ─────────────────────────────────
    path('ajustements/',                    views.liste_ajustements,  name='ajustements'),
    path('ajustements/creer/',              views.creer_ajustement,   name='ajustement_creer'),
    path('ajustements/<int:pk>/',           views.detail_ajustement,  name='detail_ajustement'),
    path('ajustements/<int:pk>/modifier/',  views.update_ajustement,  name='ajustement_update'),

    # ── Contrôles qualité ────────────────────────────────────
    path('controles/',                              views.liste_controles,  name='liste_controles'),
    path('controles/creer/',                        views.creer_controle,   name='controle_creer'),
    path('controles/creer/<int:inventaire_pk>/',    views.creer_controle,   name='controle_creer_pour'),
    path('controles/<int:pk>/',                     views.detail_controle,  name='detail_controle'),
    path('controles/<int:pk>/modifier/',            views.update_controle,  name='controle_update'),

    # ── Rapports d'inventaire ────────────────────────────────
    path('<int:pk>/rapport/',               views.creer_rapport,   name='rapport_creer'),
    path('rapports/<int:pk>/',              views.detail_rapport,  name='detail_rapport'),
    path('rapports/<int:pk>/modifier/',     views.update_rapport,  name='rapport_update'),
]