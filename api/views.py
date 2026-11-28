# api/views.py
from django.http import JsonResponse

def stats_dashboard(request):
    return JsonResponse({
        "status": "ok",
        "message": "Dashboard API"
    })
