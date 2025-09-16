# Final integrated pipeline for the Sarv-Drishti project.
# This version simulates PERSISTENT threats to enable re-alerting.

import cv2
import time
import math
from pathlib import Path
from ultralytics import YOLO
from django.core.management.base import BaseCommand
from django.utils import timezone
from api.models import Threat, TacticalUnit

# --- HELPER FUNCTIONS ---
def pixel_to_gps(image_width, image_height, pixel_x, pixel_y, center_lat, center_lon, real_world_width_m):
    """ Estimates GPS coordinates from pixel coordinates based on image metadata. """
    m_per_pixel = real_world_width_m / image_width
    offset_x_m = (pixel_x - image_width / 2) * m_per_pixel
    offset_y_m = (image_height / 2 - pixel_y) * m_per_pixel
    m_in_deg_lat = 111132.954
    m_in_deg_lon = 111320 * abs(math.cos(math.radians(center_lat)))
    est_lat = center_lat + offset_y_m / m_in_deg_lat
    est_lon = center_lon + offset_x_m / m_in_deg_lon
    return est_lat, est_lon

def calculate_distance(lat1, lon1, lat2, lon2):
    """Calculates the distance in meters between two GPS points."""
    R = 6371e3
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_lambda = math.radians(lon2 - lon1)
    # A simplified equirectangular approximation, good for small distances
    x = delta_lambda * math.cos((phi1 + phi2) / 2)
    y = math.radians(lat2 - lat1)
    return math.sqrt(x*x + y*y) * R

class Command(BaseCommand):
    help = 'Runs object detection with persistent threat tracking.'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('--- Starting Sarv-Drishti PERSISTENT THREAT Pipeline ---'))

        # --- 1. CONFIGURATION ---
        model_path = Path('./best.pt')
        YOUR_LATITUDE, YOUR_LONGITUDE = 19.3149, 84.7941
        CAMERA_REAL_WIDTH_M = 10
        
        # --- NEW: Persistence Settings ---
        MATCHING_THRESHOLD_METERS = 25  # If a new detection is within 25m of an old one, it's the same threat.
        THREAT_TIMEOUT_SECONDS = 30     # If a threat isn't seen for 30s, it's removed from the map.

        # --- 2. INITIALIZE AI MODEL & CAMERA ---
        try:
            model = YOLO(model_path)
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Could not load model: {e}"))
            return
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            self.stderr.write(self.style.ERROR("FATAL: Could not open camera."))
            return
        self.stdout.write(self.style.SUCCESS("AI model and camera initialized."))

        # --- 3. PREPARE DATABASE ---
        self.stdout.write(self.style.WARNING('Clearing all previous data...'))
        Threat.objects.all().delete()
        TacticalUnit.objects.all().delete()
        TacticalUnit.objects.create(unit_id='S1-LEAD', unit_type='LEAD', latitude=YOUR_LATITUDE, longitude=YOUR_LONGITUDE)
        self.stdout.write(self.style.SUCCESS(f"S1-LEAD deployed at your location."))

        # --- 4. MAIN DETECTION LOOP ---
        active_threats = {} # In-memory tracker for persistent threats: {db_id: {lat, lon, type, last_seen}}

        while True:
            try:
                ret, frame = cap.read()
                if not ret: break

                h, w, _ = frame.shape
                results = model.predict(frame, verbose=False, conf=0.4)
                annotated_frame = results[0].plot()
                
                current_detections = []
                if results[0].boxes:
                    for box in results[0].boxes:
                        class_name = model.names[int(box.cls[0])].upper()
                        x1, y1, x2, y2 = box.xyxy[0]
                        center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
                        lat, lon = pixel_to_gps(w, h, center_x, center_y, YOUR_LATITUDE, YOUR_LONGITUDE, CAMERA_REAL_WIDTH_M)
                        current_detections.append({'lat': lat, 'lon': lon, 'type': class_name})

                # --- NEW: Threat Matching and Updating Logic ---
                unmatched_detections = []
                matched_threat_ids = set()

                for detection in current_detections:
                    best_match = None
                    min_dist = float('inf')

                    for threat_id, threat_data in active_threats.items():
                        if detection['type'] == threat_data['type'] and threat_id not in matched_threat_ids:
                            dist = calculate_distance(detection['lat'], detection['lon'], threat_data['lat'], threat_data['lon'])
                            if dist < MATCHING_THRESHOLD_METERS and dist < min_dist:
                                min_dist = dist
                                best_match = threat_id
                    
                    if best_match:
                        # Matched an existing threat: UPDATE it
                        Threat.objects.filter(id=best_match).update(latitude=detection['lat'], longitude=detection['lon'], timestamp=timezone.now())
                        active_threats[best_match].update({'lat': detection['lat'], 'lon': detection['lon'], 'last_seen': time.time()})
                        matched_threat_ids.add(best_match)
                    else:
                        # No match found: This is a NEW threat
                        unmatched_detections.append(detection)

                # Create new threats for unmatched detections
                for detection in unmatched_detections:
                    new_threat = Threat.objects.create(
                        threat_type=detection['type'], latitude=detection['lat'], longitude=detection['lon'], confidence='MEDIUM'
                    )
                    active_threats[new_threat.id] = {'lat': new_threat.latitude, 'lon': new_threat.longitude, 'type': new_threat.threat_type, 'last_seen': time.time()}
                    self.stdout.write(self.style.WARNING(f"  -> NEW THREAT LOGGED: {new_threat.threat_type} (ID: {new_threat.id})"))

                # Cleanup old threats that haven't been seen
                threats_to_remove = [
                    threat_id for threat_id, data in active_threats.items() 
                    if time.time() - data['last_seen'] > THREAT_TIMEOUT_SECONDS
                ]
                if threats_to_remove:
                    Threat.objects.filter(id__in=threats_to_remove).delete()
                    for threat_id in threats_to_remove:
                        del active_threats[threat_id]
                    self.stdout.write(self.style.ERROR(f"  -> Threat(s) timed out and removed from map: {threats_to_remove}"))

                # Display the live feed
                cv2.imshow("Sarv-Drishti Live Feed", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'): break
                time.sleep(0.5)

            except KeyboardInterrupt: break

        # Release resources
        cap.release()
        cv2.destroyAllWindows()
        self.stdout.write(self.style.SUCCESS("Live pipeline stopped."))