from django.shortcuts import render
from django.http import HttpResponse
from rest_framework.decorators import api_view
from rest_framework.response import Response
from gtts import gTTS
from io import BytesIO

# Make sure these imports match your project structure
from .models import TacticalUnit, Threat
from .serializers import TacticalUnitSerializer, ThreatSerializer
from .utils import generate_alerts

# This dictionary will act as our server's short-term memory for the last alert time per threat.
# It will persist as long as the server is running.
last_alert_cache = {}

# --- Page Rendering Views ---

def home_view(request):
    """
    Serves the home.html landing page.
    This function is called when a user visits the root URL ('/').
    """
    return render(request, 'home.html')

def dashboard_view(request):
    """
    Serves the dashboard.html file with the live map.
    This function is called when a user visits the '/dashboard/' URL.
    """
    return render(request, 'dashboard.html')

# --- API Data Endpoints ---

@api_view(['POST'])
def clear_alerts(request):
    """
    API endpoint to clear all alert history.
    Call this when restarting video capture.
    """
    global last_alert_cache
    last_alert_cache = {}
    return Response({'status': 'Alert cache cleared'})

@api_view(['GET'])
def situation_view(request):
    """
    API endpoint to fetch all unit and threat data for the map.
    """
    units = TacticalUnit.objects.all()
    threats = Threat.objects.all()
    
    unit_serializer = TacticalUnitSerializer(units, many=True)
    threat_serializer = ThreatSerializer(threats, many=True)
    
    data = {
        'units': unit_serializer.data,
        'threats': threat_serializer.data,
    }
    
    return Response(data)

@api_view(['GET'])
def alert_view(request):
    """
    API endpoint that generates and returns alerts, including repeated warnings
    for persistent threats based on the logic in utils.py.
    """
    global last_alert_cache
    
    units = TacticalUnit.objects.all()
    threats = Threat.objects.all()
    
    # Designate S1-LEAD as the "player" for alert calculations.
    player_unit = units.filter(unit_id='S1-LEAD').first()
    alerts = []
    
    if player_unit and threats.exists():
        # The view now passes the cache to the engine and gets the updated cache back.
        alerts, updated_cache = generate_alerts(player_unit, threats, last_alert_cache)
        last_alert_cache = updated_cache
        
    return Response(alerts)

@api_view(['POST'])
def tts_view(request):
    """
    API endpoint for Text-to-Speech conversion.
    Expects a POST request with {'text': 'message to speak'}.
    """
    text_to_speak = request.data.get('text', 'No text provided.')
    
    if not text_to_speak:
        return Response({'error': 'Text field is required.'}, status=400)
        
    try:
        # Use English ('en') and an Indian accent ('co.in')
        try:
            tts = gTTS(text=text_to_speak, lang='en', tld='co.in')
            mp3_fp = BytesIO()
            tts.write_to_fp(mp3_fp)
            mp3_fp.seek(0)
            
            response = HttpResponse(mp3_fp, content_type='audio/mpeg')
            return response
        except Exception as tts_error:
            print(f"TTS Error: {str(tts_error)}")  # Log the specific TTS error
            return Response({
                'error': 'TTS service unavailable. Please check internet connection.',
                'details': str(tts_error)
            }, status=503)  # Service Unavailable
            
    except Exception as e:
        print(f"Unexpected Error in TTS view: {str(e)}")  # Log any other errors
        return Response({
            'error': 'Internal server error in TTS service',
            'details': str(e)
        }, status=500)