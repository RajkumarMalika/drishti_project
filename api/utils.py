# This file contains the core "Alert Engine" logic with a re-alerting timer.
import math
import time

# --- NEW: Re-alerting settings ---
ALERT_INTERVAL_SECONDS = 60 # Repeat alert for a persistent threat every 60 seconds.

def calculate_distance_and_bearing(lat1, lon1, lat2, lon2):
    """Calculates the distance (in meters) and bearing between two GPS points."""
    R = 6371e3  # Earth's radius in meters
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = R * c

    y = math.sin(delta_lambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(delta_lambda)
    bearing = (math.degrees(math.atan2(y, x)) + 360) % 360
    
    return distance, bearing

def bearing_to_direction(bearing_degrees):
    """Converts a bearing in degrees to a cardinal direction."""
    directions = ["North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest"]
    index = round(bearing_degrees / 45) % 8
    return directions[index]

def generate_alerts(player_unit, threats, last_alert_cache):
    """
    Generates alerts for nearby threats, re-alerting every 60 seconds for persistent threats.
    """
    alerts_to_send = []
    current_time = time.time()

    for threat in threats:
        distance, bearing = calculate_distance_and_bearing(
            player_unit.latitude, player_unit.longitude,
            threat.latitude, threat.longitude
        )
        
        # Only consider threats within a 2km radius
        if distance <= 2000:
            last_alert_time = last_alert_cache.get(threat.id)
            
            # Check if we should issue an alert for this threat
            if not last_alert_time or (current_time - last_alert_time) >= ALERT_INTERVAL_SECONDS:
                direction = bearing_to_direction(bearing)
                alert_text = f"ALERT: {threat.threat_type.upper()}, {int(distance)} meters, {direction}."
                
                alerts_to_send.append({ 'text': alert_text, 'threat_id': threat.id })
                
                # Update the cache with the current time for this threat
                last_alert_cache[threat.id] = current_time
            
    return alerts_to_send, last_alert_cache