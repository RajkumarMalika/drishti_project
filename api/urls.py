# This file routes URLs specifically for the 'api' application.
# from django.urls import path
# from .views import situation_view, alert_view, tts_view

# urlpatterns = [
#     # The original endpoint to get the full battlefield situation (units & threats)
#     path('situation/', situation_view, name='situation'),
    
#     # New endpoint specifically for fetching real-time alerts
#     path('alerts/', alert_view, name='alerts'),
    
#     # New endpoint for generating Text-to-Speech audio from an alert message
#     path('tts/', tts_view, name='tts'),
# ]

from django.urls import path
from . import views

# This defines the URL patterns for your application.
# The name='...' argument is crucial for using the {% url %} tag in your HTML templates,
# making your links more robust and easier to manage.
urlpatterns = [
    # Page URLs: These paths serve your HTML pages.
    # The root path '' will now serve your home.html landing page.
    path('', views.home_view, name='home'),
    
    # The '/dashboard/' path will serve your integrated dashboard with the live map.
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # API URLs: These paths are used by the frontend JavaScript to fetch data.
    # They are not meant to be visited directly by a user.
    path('api/v1/situation/', views.situation_view, name='situation'),
    path('api/v1/alerts/', views.alert_view, name='alerts'),
    path('api/v1/tts/', views.tts_view, name='tts'),
    path('api/v1/clear-alerts/', views.clear_alerts, name='clear_alerts'),
]

