# This version connects to a Raspberry Pi's Flask video stream.
import cv2
import time
import math
from pathlib import Path
from ultralytics import YOLO
from django.core.management.base import BaseCommand
from api.models import Threat, TacticalUnit

# --- HELPER FUNCTIONS (No changes here) ---
def pixel_to_gps(w, h, px, py, lat, lon, width_m):
    """ Estimates GPS coordinates from pixel coordinates. """
    m_per_pixel = width_m / w
    offset_x_m = (px - w / 2) * m_per_pixel
    offset_y_m = (h / 2 - py) * m_per_pixel
    m_in_deg_lat = 111132.954
    m_in_deg_lon = 111320 * abs(math.cos(math.radians(lat)))
    est_lat = lat + offset_y_m / m_in_deg_lat
    est_lon = lon + offset_x_m / m_in_deg_lon
    return est_lat, est_lon

class Command(BaseCommand):
    help = 'Connects to a Raspberry Pi Flask video stream and runs object detection.'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('--- Starting Sarv-Drishti Remote AI Pipeline ---'))

        # --- 1. CONFIGURATION ---
        model_path = Path('./best.pt')
        
        # --- NEW: Raspberry Pi Stream URL ---
        # This URL points to the video feed provided by your Flask app.
        PI_STREAM_URL = 'http://10.254.180.87:5000/video_feed'
        
        # This metadata should ideally be sent from the Pi (e.g., via LoRa).
        # For now, we'll hardcode the Pi's assumed location.
        PI_LATITUDE, PI_LONGITUDE = 19.3149, 84.7941
        CAMERA_REAL_WIDTH_M = 100 # Approx. width in meters the Pi camera sees

        # --- 2. INITIALIZE AI MODEL ---
        try:
            model = YOLO(model_path)
            self.stdout.write(self.style.SUCCESS("AI model loaded."))
        except Exception as e:
            self.stderr.write(self.style.ERROR(f"Could not load model: {e}"))
            return

        # --- 3. CONNECT TO RASPBERRY PI STREAM ---
        self.stdout.write(self.style.WARNING(f"Attempting to connect to stream at {PI_STREAM_URL}..."))
        # OpenCV's VideoCapture is designed to read MJPEG streams directly from a URL.
        cap = cv2.VideoCapture(PI_STREAM_URL)
        if not cap.isOpened():
            self.stderr.write(self.style.ERROR(f"FATAL: Could not connect to Raspberry Pi stream. Is the Flask server running on the Pi?"))
            return
        self.stdout.write(self.style.SUCCESS("Successfully connected to Raspberry Pi stream!"))

        # --- 4. PREPARE DATABASE ---
        Threat.objects.all().delete()
        TacticalUnit.objects.all().delete()
        TacticalUnit.objects.create(unit_id='S1-LEAD', unit_type='LEAD', latitude=PI_LATITUDE, longitude=PI_LONGITUDE)
        self.stdout.write(self.style.SUCCESS(f"Friendly unit deployed at Pi's assumed location."))

        # --- 5. MAIN DETECTION LOOP ---
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    self.stdout.write(self.style.WARNING("Stream ended or frame could not be read. Reconnecting..."))
                    time.sleep(2)
                    cap.release()
                    cap = cv2.VideoCapture(PI_STREAM_URL)
                    continue

                h, w, _ = frame.shape
                results = model.predict(frame, verbose=False, conf=0.4)
                annotated_frame = results[0].plot()

                if results[0].boxes:
                    for box in results[0].boxes:
                        class_name = model.names[int(box.cls[0])].upper()
                        x1, y1, x2, y2 = box.xyxy[0]
                        center_x, center_y = (x1 + x2) / 2, (y1 + y2) / 2
                        
                        threat_lat, threat_lon = pixel_to_gps(w, h, center_x, center_y, PI_LATITUDE, PI_LONGITUDE, CAMERA_REAL_WIDTH_M)
                        
                        Threat.objects.create(
                            threat_type=class_name, latitude=threat_lat, longitude=threat_lon,
                            confidence='HIGH'
                        )
                        self.stdout.write(self.style.WARNING(f"  -> REMOTE THREAT DETECTED: {class_name}"))

                cv2.imshow("Sarv-Drishti Live Feed from Pi", annotated_frame)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        finally:
            self.stdout.write(self.style.ERROR("Closing remote connection."))
            cap.release()
            cv2.destroyAllWindows()

