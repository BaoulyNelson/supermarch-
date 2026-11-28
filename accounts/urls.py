from django.urls import path
from .views import register
from accounts import views

app_name = 'accounts'

urlpatterns = [
    path('register/', register, name='register'),
    path('profile/', views.profile, name='profile'),
    path('settings/', views.settings_view, name='settings'),
    path('settings/profile/update/', views.update_profile, name='update_profile'),
    path('settings/password/change/', views.change_password, name='change_password'),
    path('settings/notifications/update/', views.update_notification_preferences, name='update_notifications'),
    path('settings/privacy/update/', views.update_privacy_settings, name='update_privacy'),
    path('settings/2fa/enable/', views.enable_2fa, name='enable_2fa'),
    path('settings/data/download/', views.download_user_data, name='download_data'),
    path('settings/account/deactivate/', views.deactivate_account, name='deactivate_account'),
    path('settings/account/delete/', views.delete_account, name='delete_account'),


]
