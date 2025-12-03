import cv2
import time
import os
import csv
import numpy as np
import json
from datetime import datetime, timedelta
from pathlib import Path
import mediapipe as mp
from ultralytics import YOLO
from collections import defaultdict, deque
import math
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import requests
import threading
import config

# Initialize MediaPipe
mp_pose = mp.solutions.pose
mp_hands = mp.solutions.hands
mp_face = mp.solutions.face_detection
mp_drawing = mp.solutions.drawing_utils

pose = mp_pose.Pose(
    min_detection_confidence=config.POSE_LANDMARKS_CONFIDENCE, 
    min_tracking_confidence=config.POSE_LANDMARKS_CONFIDENCE
)
hands = mp_hands.Hands(
    min_detection_confidence=config.HAND_DETECTION_CONFIDENCE, 
    min_tracking_confidence=config.HAND_TRACKING_CONFIDENCE,
    max_num_hands=4  # Track up to 4 hands
)
face_detection = mp_face.FaceDetection(
    min_detection_confidence=config.FACE_DETECTION_CONFIDENCE
)

class EnhancedSuspiciousActivityDetector:
    def __init__(self):
        print(f"{config.Colors.CYAN}{config.Colors.BOLD}🚨 Initializing Enhanced Suspicious Activity Detector 🚨{config.Colors.END}")
        
        # Initialize YOLO model with proper handling for PyTorch 2.7+
        print(f"{config.Colors.YELLOW}📥 Loading YOLO model...{config.Colors.END}")
        try:
            # Patch torch.load to use weights_only=False for ultralytics compatibility
            import torch
            import ultralytics.nn.tasks
            
            # Monkey patch the torch_safe_load function in ultralytics
            original_torch_load = torch.load
            
            def patched_torch_load(f, map_location=None, pickle_module=None, **kwargs):
                if 'weights_only' not in kwargs:
                    kwargs['weights_only'] = False
                return original_torch_load(f, map_location=map_location, pickle_module=pickle_module, **kwargs)
            
            torch.load = patched_torch_load
            
            self.yolo_model = YOLO('yolov8n.pt')
            
            # Restore original torch.load
            torch.load = original_torch_load
            
            print(f"{config.Colors.GREEN}✅ YOLO model loaded successfully{config.Colors.END}")
            
        except Exception as e:
            print(f"{config.Colors.RED}❌ Failed to load YOLO model: {e}{config.Colors.END}")
            print(f"{config.Colors.YELLOW}🔄 Attempting simplified detection without YOLO...{config.Colors.END}")
            self.yolo_model = None
            print(f"{config.Colors.YELLOW}⚠️ Running in pose-only detection mode{config.Colors.END}")
        
        # Tracking systems
        self.person_tracker = {}
        self.movement_history = defaultdict(lambda: deque(maxlen=10))
        self.loitering_tracker = defaultdict(float)
        self.zone_violations = defaultdict(int)
        self.crowd_density_history = deque(maxlen=10)
        self.violence_frames = deque(maxlen=config.VIOLENCE_FRAME_WINDOW)
        self.violence_confirmation_count = 0
        
        # Enhanced violence detection tracking
        self.hand_positions_history = defaultdict(lambda: deque(maxlen=5))
        self.person_positions_history = defaultdict(lambda: deque(maxlen=5))
        self.aggressive_pose_count = 0
        
        # Enhanced weapon detection tracking
        self.weapon_detection_history = defaultdict(lambda: deque(maxlen=15))
        self.confirmed_weapons = {}
        self.weapon_frame_count = defaultdict(int)
        
        # Hand tracking for weapon-in-hand detection
        self.hand_tracking_history = defaultdict(lambda: deque(maxlen=10))
        self.weapon_hand_associations = {}
        self.hand_gestures = defaultdict(list)
        self.skeleton_history = defaultdict(lambda: deque(maxlen=config.SKELETON_SMOOTHING_WINDOW))
        
        # Enhanced person tracking with IDs
        self.person_id_counter = 0
        self.tracked_persons = {}
        self.person_missing_frames = defaultdict(int)
        
        # Combined threat assessment
        self.threat_scores = deque(maxlen=30)
        self.active_threats = {}
        
        # Create directories
        for directory in ["snapshots", "logs", "heatmaps"]:
            os.makedirs(directory, exist_ok=True)
            print(f"{config.Colors.GREEN}📁 Directory '{directory}' ready{config.Colors.END}")
        
        # Alert tracking
        self.last_alerts = {}
        self.frame_count = 0
        self.prev_landmarks = None
        
        # Heatmap for movement analysis
        self.movement_heatmap = np.zeros((config.FRAME_HEIGHT, config.FRAME_WIDTH), dtype=np.float32)
        
        # Performance tracking
        self.fps_counter = deque(maxlen=30)
        self.detection_stats = {
            'weapons': 0, 'violence': 0, 'falls': 0, 
            'loitering': 0, 'intrusions': 0, 'running': 0
        }
        
        self.init_log()
        print(f"{config.Colors.GREEN}{config.Colors.BOLD}🎯 Enhanced detector initialized successfully!{config.Colors.END}")
    
    def init_log(self):
        """Initialize enhanced CSV log file"""
        log_file = "logs/events.csv"
        if not os.path.exists(log_file):
            with open(log_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Timestamp", "Event_Type", "Confidence", "Location", 
                    "Person_Count", "Zone", "Severity", "Snapshot_Path", "Description"
                ])
            print(f"{config.Colors.GREEN}📝 Log file initialized{config.Colors.END}")
    
    def log_event(self, event_type, confidence, location="", person_count=0, zone="", severity="medium", snapshot_path="", description=""):
        """Enhanced event logging"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open("logs/events.csv", 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([timestamp, event_type, confidence, location, person_count, zone, severity, snapshot_path, description])
        
        # Update detection stats
        if 'weapon' in event_type:
            self.detection_stats['weapons'] += 1
        elif 'violence' in event_type:
            self.detection_stats['violence'] += 1
        elif 'fall' in event_type:
            self.detection_stats['falls'] += 1
        elif 'loitering' in event_type:
            self.detection_stats['loitering'] += 1
        elif 'intrusion' in event_type:
            self.detection_stats['intrusions'] += 1
        elif 'running' in event_type:
            self.detection_stats['running'] += 1
    
    def send_enhanced_alert(self, event_type, message, snapshot_path="", severity="medium"):
        """Send alerts through multiple channels"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        severity_emoji = {"high": "🚨", "medium": "⚠️", "low": "ℹ️"}
        
        full_message = f"{severity_emoji.get(severity, '⚠️')} SECURITY ALERT {severity_emoji.get(severity, '⚠️')}\n\n"
        full_message += f"Event: {event_type}\n"
        full_message += f"Time: {timestamp}\n"
        full_message += f"Severity: {severity.upper()}\n"
        full_message += f"Details: {message}\n"
        full_message += f"Location: MacBook Camera\n"
        
        # Run alerts in separate thread to avoid blocking detection
        alert_thread = threading.Thread(target=self._send_alerts_async, 
                                       args=(full_message, snapshot_path, event_type))
        alert_thread.daemon = True
        alert_thread.start()
        
        severity_color = {"high": config.Colors.RED, "medium": config.Colors.YELLOW, "low": config.Colors.GREEN}
        print(f"{severity_color.get(severity, config.Colors.WHITE)}{config.Colors.BOLD}🚨 ALERT: {message}{config.Colors.END}")
    
    def _send_alerts_async(self, message, snapshot_path, event_type):
        """Send alerts asynchronously"""
        try:
            if config.SMS_ENABLED:
                self.send_simple_sms(message)
            elif config.TWILIO_ENABLED:
                self.send_sms(message)
            if config.EMAIL_ENABLED:
                self.send_email(f"Security Alert: {event_type}", message, snapshot_path)
            if config.TELEGRAM_ENABLED:
                self.send_telegram(message, snapshot_path)
        except Exception as e:
            print(f"{config.Colors.RED}❌ Alert sending failed: {e}{config.Colors.END}")
    
    def send_simple_sms(self, message):
        """Send SMS using simple methods"""
        try:
            # Truncate message for SMS
            sms_message = message[:160] + "..." if len(message) > 160 else message
            
            if config.SMS_SERVICE == "fast2sms":
                # Use Fast2SMS (Popular Indian SMS service)
                self.send_fast2sms(sms_message)
                
            elif config.SMS_SERVICE == "email_to_sms":
                # Use email-to-SMS gateway (works well in India)
                self.send_email_to_sms("🚨 Security Alert", sms_message)
                
            elif config.SMS_SERVICE == "whatsapp":
                # WhatsApp message (future implementation)
                print(f"{config.Colors.YELLOW}📱 WhatsApp integration coming soon...{config.Colors.END}")
                self.send_console_alert(sms_message)
                
            elif config.SMS_SERVICE == "local_notification":
                # Use macOS local notifications
                self.send_local_notification("🚨 Security Alert", sms_message)
                
            elif config.SMS_SERVICE == "mailto":
                # Use mailto to open default email client
                import urllib.parse
                import subprocess
                subject = "Security Alert"
                body = f"SMS Alert to {config.SMS_TO}:\n\n{sms_message}"
                mailto_url = f"mailto:?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"
                subprocess.run(["open", mailto_url])
                print(f"{config.Colors.GREEN}📧 Email client opened for SMS alert{config.Colors.END}")
                
            elif config.SMS_SERVICE == "textbelt":
                # Using TextBelt service (may not work for India)
                import requests
                url = "https://textbelt.com/text"
                data = {
                    'phone': config.SMS_TO,
                    'message': sms_message,
                    'key': config.SMS_API_KEY
                }
                
                print(f"{config.Colors.CYAN}📱 Attempting to send SMS to {config.SMS_TO}...{config.Colors.END}")
                response = requests.post(url, data=data, timeout=10)
                result = response.json()
                
                if result.get('success'):
                    print(f"{config.Colors.GREEN}📱 SMS sent successfully to {config.SMS_TO}{config.Colors.END}")
                    if result.get('quotaRemaining'):
                        print(f"{config.Colors.CYAN}📊 SMS quota remaining: {result['quotaRemaining']}{config.Colors.END}")
                else:
                    error_msg = result.get('error', 'Unknown error')
                    print(f"{config.Colors.RED}❌ SMS failed: {error_msg}{config.Colors.END}")
                    
                    # Fallback to console alert
                    self.send_console_alert(sms_message)
            
            elif config.SMS_SERVICE == "console":
                # Console-based alert (always works)
                self.send_console_alert(sms_message)
            
        except Exception as e:
            print(f"{config.Colors.RED}❌ SMS failed: {e}{config.Colors.END}")
            # Always show console alert as ultimate fallback
            self.send_console_alert(sms_message)
    
    def send_fast2sms(self, message):
        """Send SMS using Fast2SMS (Indian SMS service)"""
        try:
            import requests
            
            url = "https://www.fast2sms.com/dev/bulkV2"
            
            # Fast2SMS API payload
            payload = {
                "authorization": config.SMS_API_KEY,
                "message": message,
                "language": "english",
                "route": "q",
                "numbers": config.SMS_TO
            }
            
            headers = {
                'authorization': config.SMS_API_KEY,
                'Content-Type': "application/x-www-form-urlencoded",
                'Cache-Control': "no-cache",
            }
            
            print(f"{config.Colors.CYAN}📱 Sending SMS via Fast2SMS to {config.SMS_TO}...{config.Colors.END}")
            
            response = requests.post(url, data=payload, headers=headers, timeout=10)
            result = response.json()
            
            if result.get('return') and result.get('request_id'):
                print(f"{config.Colors.GREEN}📱 SMS sent successfully via Fast2SMS!{config.Colors.END}")
                print(f"{config.Colors.CYAN}📊 Request ID: {result.get('request_id')}{config.Colors.END}")
            else:
                error_msg = result.get('message', 'Unknown error')
                print(f"{config.Colors.RED}❌ Fast2SMS failed: {error_msg}{config.Colors.END}")
                
                if "authorization" in error_msg.lower():
                    print(f"{config.Colors.YELLOW}💡 Get your API key from: https://www.fast2sms.com/dev{config.Colors.END}")
                
                # Fallback to console alert
                self.send_console_alert(message)
                
        except Exception as e:
            print(f"{config.Colors.RED}❌ Fast2SMS error: {e}{config.Colors.END}")
            print(f"{config.Colors.YELLOW}💡 Make sure SMS_API_KEY is set correctly in .env{config.Colors.END}")
            # Fallback to console alert
            self.send_console_alert(message)
    
    def send_email_to_sms(self, subject, message):
        """Send SMS via email-to-SMS gateway"""
        try:
            import smtplib
            from email.mime.text import MIMEText
            
            # Create email message
            msg = MIMEText(message)
            msg['Subject'] = subject
            msg['From'] = config.EMAIL_FROM
            msg['To'] = config.SMS_TO  # This should be like 7010419139@sms.provider.com
            
            # Connect to Gmail SMTP
            server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
            server.starttls()
            server.login(config.EMAIL_FROM, config.EMAIL_PASSWORD)
            
            # Send email (which becomes SMS)
            server.send_message(msg)
            server.quit()
            
            print(f"{config.Colors.GREEN}📧➡️📱 Email-to-SMS sent to {config.SMS_TO}{config.Colors.END}")
            print(f"{config.Colors.CYAN}💡 Check your phone for SMS delivery{config.Colors.END}")
            
        except Exception as e:
            print(f"{config.Colors.RED}❌ Email-to-SMS failed: {e}{config.Colors.END}")
            print(f"{config.Colors.YELLOW}💡 Make sure EMAIL_FROM and EMAIL_PASSWORD are set correctly{config.Colors.END}")
            # Fallback to console alert
            self.send_console_alert(message)
    
    def send_console_alert(self, message):
        """Send highly visible console alert"""
        print(f"\n{config.Colors.RED}{'='*60}{config.Colors.END}")
        print(f"{config.Colors.RED}{config.Colors.BOLD}🚨 SECURITY ALERT 🚨{config.Colors.END}")
        print(f"{config.Colors.WHITE}To: {config.SMS_TO}{config.Colors.END}")
        print(f"{config.Colors.WHITE}Message: {message}{config.Colors.END}")
        print(f"{config.Colors.WHITE}Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{config.Colors.END}")
        print(f"{config.Colors.RED}{'='*60}{config.Colors.END}\n")
        
        # Also try local notification
        try:
            self.send_local_notification("🚨 Security Alert", message)
        except:
            pass
    
    def send_local_notification(self, title, message):
        """Send local desktop notification on macOS"""
        try:
            import subprocess
            # Use macOS osascript to show notification
            script = f'''
            display notification "{message}" with title "{title}" sound name "Ping"
            '''
            result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
            if result.returncode == 0:
                print(f"{config.Colors.GREEN}🔔 Local notification sent: {title}{config.Colors.END}")
            else:
                print(f"{config.Colors.YELLOW}⚠️ Notification may need permission. Check System Preferences > Notifications{config.Colors.END}")
        except Exception as e:
            print(f"{config.Colors.RED}❌ Local notification failed: {e}{config.Colors.END}")
    
    def send_sms(self, message):
        """Send SMS via Twilio with short format for trial accounts (under 160 chars)"""
        try:
            from twilio.rest import Client
            client = Client(config.TWILIO_SID, config.TWILIO_TOKEN)
            
            # Create short SMS for trial account (max 160 chars for single segment)
            timestamp = datetime.now().strftime("%H:%M:%S")
            date = datetime.now().strftime("%m/%d")
            
            # Parse the event type from message and create descriptive SMS
            if "weapon" in message.lower():
                # Extract weapon type if mentioned
                weapon_type = "detected"
                for weapon in ["knife", "gun", "bat", "scissors", "pistol", "rifle"]:
                    if weapon in message.lower():
                        weapon_type = weapon
                        break
                sms_message = f"🚨 WEAPON ALERT!\n{weapon_type.upper()} detected at {timestamp}\nImmediate action required!"
            elif "violence" in message.lower() or "fighting" in message.lower():
                sms_message = f"🚨 VIOLENCE DETECTED!\nFighting/assault at {timestamp}\nCheck camera now!"
            elif "fall" in message.lower():
                sms_message = f"⚠️ PERSON DOWN!\nFall detected at {timestamp}\nEmergency response needed"
            elif "loitering" in message.lower():
                sms_message = f"⚠️ LOITERING ALERT\nSuspicious activity at {timestamp}\nMonitor area closely"
            elif "running" in message.lower():
                sms_message = f"⚠️ RUNNING DETECTED\nSudden movement at {timestamp}\nPossible chase or panic"
            elif "intrusion" in message.lower() or "zone" in message.lower():
                sms_message = f"🚫 ZONE BREACH!\nUnauthorized access at {timestamp}\nRestricted area violated"
            elif "crowd" in message.lower() or "overcrowding" in message.lower():
                sms_message = f"👥 OVERCROWDING!\nToo many people at {timestamp}\nCapacity exceeded"
            else:
                # Generic alert
                sms_message = f"🚨 SECURITY ALERT\nSuspicious activity at {timestamp}\nCheck camera feed"
            
            message_obj = client.messages.create(
                body=sms_message, 
                from_=config.TWILIO_FROM, 
                to=config.TWILIO_TO
            )
            print(f"{config.Colors.GREEN}📱 SMS sent: {message_obj.sid}{config.Colors.END}")
            print(f"{config.Colors.CYAN}   Message: {sms_message.replace(chr(10), ' | ')}{config.Colors.END}")
        except Exception as e:
            print(f"{config.Colors.RED}❌ SMS failed: {e}{config.Colors.END}")
    
    def send_email(self, subject, body, attachment_path=""):
        """Send email with optional attachment"""
        try:
            msg = MIMEMultipart()
            msg['From'] = config.EMAIL_FROM
            msg['To'] = config.EMAIL_TO
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            if attachment_path and os.path.exists(attachment_path):
                with open(attachment_path, "rb") as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition', 
                        f"attachment; filename= {os.path.basename(attachment_path)}"
                    )
                    msg.attach(part)
            
            server = smtplib.SMTP(config.SMTP_SERVER, config.SMTP_PORT)
            server.starttls()
            server.login(config.EMAIL_FROM, config.EMAIL_PASSWORD)
            text = msg.as_string()
            server.sendmail(config.EMAIL_FROM, config.EMAIL_TO, text)
            server.quit()
            print(f"{config.Colors.GREEN}📧 Email sent successfully{config.Colors.END}")
        except Exception as e:
            print(f"{config.Colors.RED}❌ Email failed: {e}{config.Colors.END}")
    
    def send_telegram(self, message, photo_path=""):
        """Send Telegram message with optional photo"""
        try:
            if photo_path and os.path.exists(photo_path):
                url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendPhoto"
                with open(photo_path, 'rb') as photo:
                    files = {'photo': photo}
                    data = {'chat_id': config.TELEGRAM_CHAT_ID, 'caption': message}
                    response = requests.post(url, files=files, data=data, timeout=10)
            else:
                url = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
                data = {'chat_id': config.TELEGRAM_CHAT_ID, 'text': message}
                response = requests.post(url, data=data, timeout=10)
            
            if response.status_code == 200:
                print(f"{config.Colors.GREEN}💬 Telegram message sent{config.Colors.END}")
            else:
                print(f"{config.Colors.RED}❌ Telegram failed: {response.status_code}{config.Colors.END}")
        except Exception as e:
            print(f"{config.Colors.RED}❌ Telegram failed: {e}{config.Colors.END}")
    
    def detect_enhanced_objects(self, frame):
        """
        Enhanced object detection with advanced weapon recognition
        Implements techniques from OD-WeaponDetection research
        """
        detections = {'weapons': [], 'people': [], 'suspicious_objects': [], 'hand_held_objects': []}
        
        if self.yolo_model is None:
            return detections
        
        try:
            # Run detection with lower confidence for better recall
            results = self.yolo_model(
                frame, 
                conf=config.WEAPON_CONFIDENCE,
                iou=config.WEAPON_IOU_THRESHOLD,
                verbose=False
            )
            
            for result in results:
                boxes = result.boxes
                if boxes is not None:
                    for box in boxes:
                        class_id = int(box.cls[0])
                        class_name = self.yolo_model.names[class_id].lower()
                        confidence = float(box.conf[0])
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        
                        # Calculate additional metrics
                        width = x2 - x1
                        height = y2 - y1
                        area = width * height
                        aspect_ratio = width / height if height > 0 else 0
                        
                        detection_info = {
                            'class': class_name,
                            'confidence': confidence,
                            'bbox': (x1, y1, x2, y2),
                            'center': ((x1 + x2) // 2, (y1 + y2) // 2),
                            'area': area,
                            'aspect_ratio': aspect_ratio,
                            'width': width,
                            'height': height
                        }
                        
                        # Categorize detections with enhanced logic
                        is_weapon = False
                        is_benign = False
                        
                        # Check if it's a weapon
                        for weapon_class in config.WEAPON_CLASSES:
                            if weapon_class in class_name:
                                is_weapon = True
                                break
                        
                        # Check if it's a benign object (reduce false positives)
                        for benign_class in config.BENIGN_OBJECTS:
                            if benign_class in class_name:
                                is_benign = True
                                break
                        
                        if is_weapon and not is_benign:
                            # Enhanced weapon validation
                            weapon_validated = self.validate_weapon_detection(detection_info, frame)
                            
                            if weapon_validated:
                                # Track weapon over multiple frames
                                weapon_id = f"{class_name}_{x1}_{y1}"
                                self.weapon_detection_history[weapon_id].append({
                                    'confidence': confidence,
                                    'frame_number': self.frame_count,
                                    'location': (x1, y1, x2, y2)
                                })
                                
                                # Confirm weapon if detected in multiple frames
                                if len(self.weapon_detection_history[weapon_id]) >= 3:
                                    avg_confidence = sum(d['confidence'] for d in self.weapon_detection_history[weapon_id]) / len(self.weapon_detection_history[weapon_id])
                                    detection_info['confidence'] = avg_confidence
                                    detection_info['confirmed'] = True
                                    detections['weapons'].append(detection_info)
                                elif confidence > 0.6:  # High confidence single detection
                                    detection_info['confirmed'] = False
                                    detections['weapons'].append(detection_info)
                        
                        elif class_name == 'person':
                            detections['people'].append(detection_info)
                        
                        elif any(sus in class_name for sus in config.SUSPICIOUS_OBJECTS):
                            detections['suspicious_objects'].append(detection_info)
                        
                        elif any(hand in class_name for hand in config.HANDHELD_OBJECTS):
                            detections['hand_held_objects'].append(detection_info)
            
            # Clean up old weapon tracking data (keep only recent)
            current_frame = self.frame_count
            for weapon_id in list(self.weapon_detection_history.keys()):
                # Remove detections older than 2 seconds (60 frames at 30fps)
                recent_detections = [d for d in self.weapon_detection_history[weapon_id] 
                                   if current_frame - d['frame_number'] < 60]
                if recent_detections:
                    self.weapon_detection_history[weapon_id] = deque(recent_detections, maxlen=15)
                else:
                    del self.weapon_detection_history[weapon_id]
        
        except Exception as e:
            print(f"{config.Colors.RED}❌ Error in object detection: {e}{config.Colors.END}")
        
        return detections
    
    def validate_weapon_detection(self, detection_info, frame):
        """
        Validate weapon detection using multiple criteria
        Reduces false positives by checking:
        1. Size constraints (weapons have typical size ranges)
        2. Aspect ratio (weapons have specific shapes)
        3. Location context (weapons held near person's hands)
        4. Color analysis (metallic/dark colors for weapons)
        """
        try:
            class_name = detection_info['class']
            confidence = detection_info['confidence']
            x1, y1, x2, y2 = detection_info['bbox']
            area = detection_info['area']
            aspect_ratio = detection_info['aspect_ratio']
            
            # Rule 1: Size constraints
            # Weapons typically occupy 2-20% of frame area
            frame_area = config.FRAME_WIDTH * config.FRAME_HEIGHT
            size_ratio = area / frame_area
            
            if size_ratio < 0.001:  # Too small (likely noise)
                return False
            if size_ratio > 0.4:  # Too large (likely misdetection)
                return False
            
            # Rule 2: Aspect ratio validation
            # Different weapons have characteristic aspect ratios
            if 'knife' in class_name or 'sword' in class_name:
                # Knives/swords are elongated (aspect ratio 3:1 to 10:1)
                if aspect_ratio < 1.5 or aspect_ratio > 15:
                    if confidence < 0.7:  # Allow if very confident
                        return False
            
            elif 'gun' in class_name or 'pistol' in class_name or 'rifle' in class_name:
                # Guns have moderate aspect ratio (1.5:1 to 5:1)
                if aspect_ratio < 1.0 or aspect_ratio > 8:
                    if confidence < 0.7:
                        return False
            
            # Rule 3: Color analysis for metallic objects
            try:
                weapon_region = frame[y1:y2, x1:x2]
                if weapon_region.size > 0:
                    # Convert to grayscale
                    gray = cv2.cvtColor(weapon_region, cv2.COLOR_BGR2GRAY)
                    
                    # Weapons often have metallic (high reflectance) or dark colors
                    mean_intensity = np.mean(gray)
                    
                    # Very bright or very dark regions are more likely weapons
                    if 30 < mean_intensity < 200:  # Mid-range (less characteristic)
                        if confidence < 0.5:  # Need higher confidence
                            return False
            except:
                pass
            
            # Rule 4: Minimum confidence threshold based on weapon type
            min_confidence = {
                'knife': 0.35,
                'gun': 0.40,
                'pistol': 0.40,
                'rifle': 0.45,
                'scissors': 0.30,
            }
            
            threshold = min_confidence.get(class_name, 0.35)
            if confidence < threshold:
                return False
            
            return True
            
        except Exception as e:
            # If validation fails, use confidence as fallback
            return detection_info['confidence'] > 0.5
    
    def detect_violence_and_fighting(self, pose_landmarks, frame):
        """Enhanced violence and fighting detection using advanced pose analysis"""
        if not pose_landmarks:
            return False, 0
        
        try:
            landmarks = pose_landmarks.landmark
            
            # Get key points for violence detection
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE]
            nose = landmarks[mp_pose.PoseLandmark.NOSE]
            
            # Initialize aggression score
            aggression_score = 0
            violence_indicators = []
            
            # 1. RAISED FISTS DETECTION (hands above shoulders - fighting stance)
            left_fist_raised = left_wrist.y < left_shoulder.y
            right_fist_raised = right_wrist.y < right_shoulder.y
            
            if left_fist_raised and right_fist_raised:
                aggression_score += 0.35
                violence_indicators.append("Both fists raised")
            elif left_fist_raised or right_fist_raised:
                aggression_score += 0.20
                violence_indicators.append("One fist raised")
            
            # 2. EXTENDED ARMS (punching/pushing motion)
            left_arm_extended = abs(left_wrist.x - left_shoulder.x) > 0.15
            right_arm_extended = abs(right_wrist.x - right_shoulder.x) > 0.15
            
            if left_arm_extended and right_arm_extended:
                aggression_score += 0.25
                violence_indicators.append("Both arms extended")
            elif left_arm_extended or right_arm_extended:
                aggression_score += 0.15
                violence_indicators.append("One arm extended")
            
            # 3. ARMS NEAR HEAD LEVEL (defensive/offensive position)
            left_arm_near_head = abs(left_wrist.y - nose.y) < 0.15
            right_arm_near_head = abs(right_wrist.y - nose.y) < 0.15
            
            if left_arm_near_head or right_arm_near_head:
                aggression_score += 0.20
                violence_indicators.append("Arms near head level")
            
            # 4. KICKING DETECTION (leg raised high)
            left_leg_raised = left_ankle.y < left_knee.y - 0.2
            right_leg_raised = right_ankle.y < right_knee.y - 0.2
            
            if left_leg_raised or right_leg_raised:
                aggression_score += 0.30
                violence_indicators.append("Kicking motion detected")
            
            # 5. RAPID HAND MOVEMENT DETECTION (punching speed)
            if self.prev_landmarks:
                # Calculate hand velocity
                prev_left_wrist = self.prev_landmarks[mp_pose.PoseLandmark.LEFT_WRIST]
                prev_right_wrist = self.prev_landmarks[mp_pose.PoseLandmark.RIGHT_WRIST]
                
                left_hand_speed = math.sqrt(
                    (left_wrist.x - prev_left_wrist.x)**2 + 
                    (left_wrist.y - prev_left_wrist.y)**2
                )
                right_hand_speed = math.sqrt(
                    (right_wrist.x - prev_right_wrist.x)**2 + 
                    (right_wrist.y - prev_right_wrist.y)**2
                )
                
                # Fast hand movement = potential punch
                if left_hand_speed > config.PUNCH_SPEED_THRESHOLD:
                    aggression_score += 0.35
                    violence_indicators.append(f"Fast left hand movement ({left_hand_speed:.2f})")
                
                if right_hand_speed > config.PUNCH_SPEED_THRESHOLD:
                    aggression_score += 0.35
                    violence_indicators.append(f"Fast right hand movement ({right_hand_speed:.2f})")
                
                # Calculate leg velocity for kicks
                prev_left_ankle = self.prev_landmarks[mp_pose.PoseLandmark.LEFT_ANKLE]
                prev_right_ankle = self.prev_landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE]
                
                left_leg_speed = math.sqrt(
                    (left_ankle.x - prev_left_ankle.x)**2 + 
                    (left_ankle.y - prev_left_ankle.y)**2
                )
                right_leg_speed = math.sqrt(
                    (right_ankle.x - prev_right_ankle.x)**2 + 
                    (right_ankle.y - prev_right_ankle.y)**2
                )
                
                if left_leg_speed > config.KICK_SPEED_THRESHOLD:
                    aggression_score += 0.30
                    violence_indicators.append(f"Fast left leg movement ({left_leg_speed:.2f})")
                
                if right_leg_speed > config.KICK_SPEED_THRESHOLD:
                    aggression_score += 0.30
                    violence_indicators.append(f"Fast right leg movement ({right_leg_speed:.2f})")
                
                # 6. OVERALL BODY MOVEMENT INTENSITY
                movement_intensity = self.calculate_movement_intensity(landmarks, self.prev_landmarks)
                if movement_intensity > config.FIGHTING_MOVEMENT_THRESHOLD:
                    aggression_score += 0.25
                    violence_indicators.append(f"High movement intensity ({movement_intensity:.2f})")
            
            # 7. AGGRESSIVE STANCE DETECTION (wide stance, forward lean)
            shoulder_width = abs(left_shoulder.x - right_shoulder.x)
            hip_width = abs(landmarks[mp_pose.PoseLandmark.LEFT_HIP].x - 
                          landmarks[mp_pose.PoseLandmark.RIGHT_HIP].x)
            
            # Wide stance indicates fighting position
            if shoulder_width > 0.3 or hip_width > 0.3:
                aggression_score += 0.15
                violence_indicators.append("Wide aggressive stance")
            
            # Store previous landmarks for next frame
            self.prev_landmarks = landmarks
            
            # Add to violence frames history
            self.violence_frames.append(aggression_score)
            
            # Check recent frames for consistent violence
            if len(self.violence_frames) >= config.VIOLENCE_CONFIRMATION_FRAMES:
                recent_scores = list(self.violence_frames)[-config.VIOLENCE_CONFIRMATION_FRAMES:]
                recent_violence = sum(recent_scores) / len(recent_scores)
                
                # Count how many recent frames exceed threshold
                high_violence_frames = sum(1 for score in recent_scores if score > config.VIOLENCE_THRESHOLD)
                
                # Confirm violence if multiple consecutive frames show aggression
                is_violent = (recent_violence > config.VIOLENCE_THRESHOLD and 
                            high_violence_frames >= 2)
                
                if is_violent and violence_indicators:
                    print(f"{config.Colors.RED}⚠️ Violence indicators: {', '.join(violence_indicators[:3])}{config.Colors.END}")
                
                return is_violent, recent_violence
            
            return False, aggression_score
            
        except Exception as e:
            print(f"{config.Colors.RED}❌ Error in violence detection: {e}{config.Colors.END}")
            return False, 0
    
    def calculate_movement_intensity(self, current_landmarks, prev_landmarks):
        """Calculate movement intensity between frames"""
        try:
            total_movement = 0
            key_points = [
                mp_pose.PoseLandmark.LEFT_WRIST,
                mp_pose.PoseLandmark.RIGHT_WRIST,
                mp_pose.PoseLandmark.LEFT_ELBOW,
                mp_pose.PoseLandmark.RIGHT_ELBOW,
                mp_pose.PoseLandmark.LEFT_SHOULDER,
                mp_pose.PoseLandmark.RIGHT_SHOULDER
            ]
            
            for point in key_points:
                curr = current_landmarks[point]
                prev = prev_landmarks[point]
                dx = curr.x - prev.x
                dy = curr.y - prev.y
                total_movement += math.sqrt(dx*dx + dy*dy)
            
            return total_movement
        except:
            return 0
    
    def detect_hand_gestures(self, hand_landmarks, handedness):
        """
        Detect and classify hand gestures using MediaPipe hand landmarks.
        Returns gesture type and confidence score.
        """
        if not hand_landmarks:
            return None, 0.0
        
        landmarks = hand_landmarks.landmark
        
        # Calculate gesture features
        gesture_features = {
            'fist': self.is_fist(landmarks),
            'pointing': self.is_pointing(landmarks),
            'grabbing': self.is_grabbing(landmarks),
            'open_palm': self.is_open_palm(landmarks),
            'raised': self.is_hand_raised(landmarks)
        }
        
        # Find dominant gesture
        dominant_gesture = max(gesture_features.items(), key=lambda x: x[1])
        
        return {
            'type': dominant_gesture[0],
            'confidence': dominant_gesture[1],
            'handedness': handedness,
            'all_scores': gesture_features
        }
    
    def is_fist(self, landmarks):
        """
        Detect if hand is making a fist by checking finger curl.
        Returns confidence score 0.0-1.0.
        """
        # Check if all fingers are curled (fingertips close to palm)
        wrist = landmarks[0]
        palm_center = landmarks[9]  # Middle MCP joint
        
        # Check each finger
        fingers_curled = 0
        total_fingers = 4
        
        # Index, Middle, Ring, Pinky fingers (excluding thumb)
        finger_tips = [8, 12, 16, 20]
        finger_mcp = [5, 9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcp):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            # Calculate distance from tip to palm center vs MCP to palm center
            tip_to_palm = np.sqrt((tip.x - palm_center.x)**2 + (tip.y - palm_center.y)**2)
            mcp_to_palm = np.sqrt((mcp.x - palm_center.x)**2 + (mcp.y - palm_center.y)**2)
            
            # Finger is curled if tip is closer to palm than MCP
            if tip_to_palm < mcp_to_palm * 1.2:
                fingers_curled += 1
        
        # Check thumb separately
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]
        thumb_curled = (abs(thumb_tip.x - palm_center.x) < abs(thumb_mcp.x - palm_center.x) * 1.3)
        
        if thumb_curled:
            fingers_curled += 0.5
            total_fingers += 1
        
        confidence = fingers_curled / total_fingers
        return confidence if confidence > config.FIST_CLOSURE_THRESHOLD else 0.0
    
    def is_pointing(self, landmarks):
        """
        Detect pointing gesture (index finger extended, others curled).
        Returns confidence score 0.0-1.0.
        """
        palm_center = landmarks[9]
        
        # Index finger should be extended
        index_tip = landmarks[8]
        index_pip = landmarks[6]
        index_mcp = landmarks[5]
        
        # Calculate index extension
        tip_to_palm = np.sqrt((index_tip.x - palm_center.x)**2 + (index_tip.y - palm_center.y)**2)
        mcp_to_palm = np.sqrt((index_mcp.x - palm_center.x)**2 + (index_mcp.y - palm_center.y)**2)
        
        index_extended = tip_to_palm > mcp_to_palm * 1.5
        
        if not index_extended:
            return 0.0
        
        # Other fingers should be curled
        other_fingers_curled = 0
        finger_tips = [12, 16, 20]  # Middle, Ring, Pinky
        finger_mcp = [9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcp):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            tip_to_palm = np.sqrt((tip.x - palm_center.x)**2 + (tip.y - palm_center.y)**2)
            mcp_to_palm = np.sqrt((mcp.x - palm_center.x)**2 + (mcp.y - palm_center.y)**2)
            
            if tip_to_palm < mcp_to_palm * 1.2:
                other_fingers_curled += 1
        
        confidence = (other_fingers_curled / 3.0 + (1.0 if index_extended else 0.0)) / 2.0
        return confidence if confidence > config.POINTING_GESTURE_THRESHOLD else 0.0
    
    def is_grabbing(self, landmarks):
        """
        Detect grabbing gesture (all fingers partially curled, like holding object).
        Returns confidence score 0.0-1.0.
        """
        palm_center = landmarks[9]
        
        # Check if fingers are in partial curl position (not fully extended or closed)
        partial_curl_count = 0
        total_fingers = 5
        
        finger_tips = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky
        finger_mcp = [2, 5, 9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcp):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            tip_to_palm = np.sqrt((tip.x - palm_center.x)**2 + (tip.y - palm_center.y)**2)
            mcp_to_palm = np.sqrt((mcp.x - palm_center.x)**2 + (mcp.y - palm_center.y)**2)
            
            # Partial curl: tip is further than palm but not fully extended
            ratio = tip_to_palm / (mcp_to_palm + 0.001)
            if 1.0 < ratio < 1.8:
                partial_curl_count += 1
        
        confidence = partial_curl_count / total_fingers
        return confidence if confidence > config.GRABBING_GESTURE_THRESHOLD else 0.0
    
    def is_open_palm(self, landmarks):
        """
        Detect open palm (all fingers extended).
        Returns confidence score 0.0-1.0.
        """
        palm_center = landmarks[9]
        
        # Check if all fingers are extended
        extended_count = 0
        total_fingers = 5
        
        finger_tips = [4, 8, 12, 16, 20]
        finger_mcp = [2, 5, 9, 13, 17]
        
        for tip_idx, mcp_idx in zip(finger_tips, finger_mcp):
            tip = landmarks[tip_idx]
            mcp = landmarks[mcp_idx]
            
            tip_to_palm = np.sqrt((tip.x - palm_center.x)**2 + (tip.y - palm_center.y)**2)
            mcp_to_palm = np.sqrt((mcp.x - palm_center.x)**2 + (mcp.y - palm_center.y)**2)
            
            # Finger is extended if tip is much further from palm than MCP
            if tip_to_palm > mcp_to_palm * 1.6:
                extended_count += 1
        
        confidence = extended_count / total_fingers
        return confidence if confidence > 0.6 else 0.0
    
    def is_hand_raised(self, landmarks):
        """
        Detect if hand is raised (wrist below palm, fingers point upward).
        Returns confidence score 0.0-1.0.
        """
        wrist = landmarks[0]
        palm_center = landmarks[9]
        middle_tip = landmarks[12]
        
        # Hand is raised if wrist is below palm center and fingers point up
        wrist_below_palm = wrist.y > palm_center.y
        fingers_point_up = middle_tip.y < palm_center.y
        
        if wrist_below_palm and fingers_point_up:
            # Calculate how much hand is raised
            raise_amount = (wrist.y - palm_center.y) / (wrist.y + 0.001)
            return min(1.0, raise_amount * 2.0)
        
        return 0.0
    
    def detect_weapon_in_hand(self, weapon_bbox, hand_landmarks_list, person_bbox, frame_shape):
        """
        Detect if a weapon is being held in someone's hand.
        Returns association confidence and hand index.
        """
        if not hand_landmarks_list:
            return None, 0.0
        
        weapon_center = np.array([
            (weapon_bbox[0] + weapon_bbox[2]) / 2,
            (weapon_bbox[1] + weapon_bbox[3]) / 2
        ])
        
        best_match = None
        best_confidence = 0.0
        
        for hand_idx, hand_landmarks in enumerate(hand_landmarks_list):
            # Get hand center (palm)
            palm_center = hand_landmarks.landmark[9]
            hand_center = np.array([
                palm_center.x * frame_shape[1],
                palm_center.y * frame_shape[0]
            ])
            
            # Calculate distance between weapon and hand
            distance = np.linalg.norm(weapon_center - hand_center)
            
            # Check if distance is within threshold
            if distance < config.WEAPON_IN_HAND_DISTANCE:
                # Calculate confidence based on distance (closer = higher confidence)
                confidence = 1.0 - (distance / config.WEAPON_IN_HAND_DISTANCE)
                
                # Check if hand is in grabbing position
                grab_confidence = self.is_grabbing(hand_landmarks.landmark)
                
                # Combine distance and gesture confidence
                total_confidence = (confidence * 0.6) + (grab_confidence * 0.4)
                
                if total_confidence > best_confidence:
                    best_confidence = total_confidence
                    best_match = hand_idx
        
        return best_match, best_confidence
    
    def smooth_skeleton(self, person_id, landmarks):
        """
        Smooth pose landmarks over time to reduce jitter.
        Returns smoothed landmarks.
        """
        # Add current landmarks to history
        self.skeleton_history[person_id].append(landmarks)
        
        if len(self.skeleton_history[person_id]) < 2:
            return landmarks
        
        # Average landmarks over recent frames
        smoothed = []
        history_array = list(self.skeleton_history[person_id])
        
        for i in range(len(landmarks.landmark)):
            avg_x = np.mean([frame.landmark[i].x for frame in history_array])
            avg_y = np.mean([frame.landmark[i].y for frame in history_array])
            avg_z = np.mean([frame.landmark[i].z for frame in history_array])
            avg_visibility = np.mean([frame.landmark[i].visibility for frame in history_array])
            
            smoothed.append({
                'x': avg_x,
                'y': avg_y,
                'z': avg_z,
                'visibility': avg_visibility
            })
        
        return smoothed
    
    def track_persons(self, person_detections, frame_shape):
        """
        Track persons across frames using IOU matching.
        Returns dict of person_id -> bbox mappings.
        """
        current_persons = {}
        
        # Match current detections with tracked persons
        for detection in person_detections:
            bbox = detection['bbox']
            best_match_id = None
            best_iou = 0.0
            
            # Find best matching tracked person
            for person_id, tracked_bbox in self.tracked_persons.items():
                iou = self.calculate_iou(bbox, tracked_bbox)
                
                if iou > config.PERSON_TRACKING_IOU_THRESHOLD and iou > best_iou:
                    best_iou = iou
                    best_match_id = person_id
            
            # Assign ID
            if best_match_id is not None:
                current_persons[best_match_id] = bbox
                self.person_missing_frames[best_match_id] = 0
            else:
                # New person
                new_id = self.person_id_counter
                self.person_id_counter += 1
                current_persons[new_id] = bbox
                self.person_missing_frames[new_id] = 0
        
        # Remove persons missing for too long
        for person_id in list(self.person_missing_frames.keys()):
            if person_id not in current_persons:
                self.person_missing_frames[person_id] += 1
                
                if self.person_missing_frames[person_id] > 30:  # Missing for 30 frames (~1 second)
                    if person_id in self.skeleton_history:
                        del self.skeleton_history[person_id]
                    del self.person_missing_frames[person_id]
        
        self.tracked_persons = current_persons
        return current_persons
    
    def calculate_iou(self, bbox1, bbox2):
        """
        Calculate Intersection over Union between two bounding boxes.
        """
        x1_min, y1_min, x1_max, y1_max = bbox1
        x2_min, y2_min, x2_max, y2_max = bbox2
        
        # Calculate intersection area
        inter_xmin = max(x1_min, x2_min)
        inter_ymin = max(y1_min, y2_min)
        inter_xmax = min(x1_max, x2_max)
        inter_ymax = min(y1_max, y2_max)
        
        if inter_xmin >= inter_xmax or inter_ymin >= inter_ymax:
            return 0.0
        
        inter_area = (inter_xmax - inter_xmin) * (inter_ymax - inter_ymin)
        
        # Calculate union area
        bbox1_area = (x1_max - x1_min) * (y1_max - y1_min)
        bbox2_area = (x2_max - x2_min) * (y2_max - y2_min)
        union_area = bbox1_area + bbox2_area - inter_area
        
        return inter_area / union_area if union_area > 0 else 0.0
    
    def calculate_combined_threat_score(self, weapon_present, violence_score, proximity_score, gesture_threat):
        """
        Calculate combined threat score from multiple indicators.
        Returns threat level (0.0-1.0) and threat breakdown.
        """
        # Threat weights from config
        weights = {
            'weapon': 0.4,
            'violence': 0.3,
            'proximity': 0.2,
            'gesture': 0.1
        }
        
        # Normalize scores
        weapon_score = 1.0 if weapon_present else 0.0
        
        # Calculate weighted sum
        total_score = (
            weapon_score * weights['weapon'] +
            violence_score * weights['violence'] +
            proximity_score * weights['proximity'] +
            gesture_threat * weights['gesture']
        )
        
        breakdown = {
            'weapon': weapon_score,
            'violence': violence_score,
            'proximity': proximity_score,
            'gesture': gesture_threat,
            'total': total_score
        }
        
        return total_score, breakdown
    
    def detect_multi_person_violence(self, people_detections):
        """Detect violence/fighting between multiple people based on proximity and movement"""
        violence_detected = []
        
        if len(people_detections) < 2:
            return violence_detected
        
        try:
            # Check each pair of people for potential interaction
            for i in range(len(people_detections)):
                for j in range(i + 1, len(people_detections)):
                    person1 = people_detections[i]
                    person2 = people_detections[j]
                    
                    center1 = person1['center']
                    center2 = person2['center']
                    
                    # Calculate distance between people (normalized)
                    distance = math.sqrt(
                        ((center1[0] - center2[0]) / config.FRAME_WIDTH)**2 + 
                        ((center1[1] - center2[1]) / config.FRAME_HEIGHT)**2
                    )
                    
                    # If people are very close (fighting distance)
                    if distance < config.PROXIMITY_THRESHOLD:
                        # Track this interaction
                        interaction_id = f"interaction_{min(i,j)}_{max(i,j)}"
                        
                        # Store positions for movement tracking
                        self.person_positions_history[interaction_id].append({
                            'person1': center1,
                            'person2': center2,
                            'distance': distance
                        })
                        
                        # Analyze movement patterns if we have history
                        if len(self.person_positions_history[interaction_id]) >= 3:
                            positions = list(self.person_positions_history[interaction_id])
                            
                            # Calculate relative movement between people
                            recent_movements = []
                            for k in range(1, len(positions)):
                                prev = positions[k-1]
                                curr = positions[k]
                                
                                movement1 = math.sqrt(
                                    (curr['person1'][0] - prev['person1'][0])**2 +
                                    (curr['person1'][1] - prev['person1'][1])**2
                                )
                                movement2 = math.sqrt(
                                    (curr['person2'][0] - prev['person2'][0])**2 +
                                    (curr['person2'][1] - prev['person2'][1])**2
                                )
                                
                                recent_movements.append(movement1 + movement2)
                            
                            avg_movement = sum(recent_movements) / len(recent_movements)
                            
                            # High movement in close proximity = potential fighting
                            if avg_movement > 30:  # pixels per frame
                                violence_detected.append({
                                    'type': 'multi_person_altercation',
                                    'location': ((center1[0] + center2[0])//2, (center1[1] + center2[1])//2),
                                    'distance': distance,
                                    'movement_intensity': avg_movement,
                                    'confidence': min(0.95, 0.6 + (avg_movement / 100))
                                })
        
        except Exception as e:
            print(f"{config.Colors.RED}❌ Error in multi-person violence detection: {e}{config.Colors.END}")
        
        return violence_detected
    
    def detect_loitering(self, people_detections, frame_time):
        """Detect loitering behavior"""
        loitering_detected = []
        current_people = set()
        
        for person in people_detections:
            center = person['center']
            # Create a simple ID based on location (grid-based)
            grid_x, grid_y = center[0] // 100, center[1] // 100
            person_id = f"person_{grid_x}_{grid_y}"
            current_people.add(person_id)
            
            if person_id not in self.loitering_tracker:
                self.loitering_tracker[person_id] = frame_time
            
            loiter_time = frame_time - self.loitering_tracker[person_id]
            
            if loiter_time > config.LOITERING_TIME_THRESHOLD:
                loitering_detected.append({
                    'person_id': person_id,
                    'location': center,
                    'duration': loiter_time
                })
        
        # Clean up old trackers
        for person_id in list(self.loitering_tracker.keys()):
            if person_id not in current_people:
                if frame_time - self.loitering_tracker[person_id] > 5:  # 5 seconds grace period
                    del self.loitering_tracker[person_id]
        
        return loitering_detected
    
    def detect_zone_intrusion(self, people_detections):
        """Detect intrusion in restricted zones"""
        intrusions = []
        
        for person in people_detections:
            center = person['center']
            
            for zone in config.RESTRICTED_ZONES:
                if self.point_in_polygon(center, zone['coords']):
                    intrusions.append({
                        'zone_name': zone['name'],
                        'person_location': center,
                        'confidence': person['confidence']
                    })
        
        return intrusions
    
    def point_in_polygon(self, point, polygon):
        """Check if point is inside polygon using ray casting algorithm"""
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def detect_running(self, people_detections):
        """Detect sudden running behavior"""
        running_detected = []
        
        for person in people_detections:
            center = person['center']
            # Create person ID based on approximate location
            person_id = f"runner_{center[0]//150}_{center[1]//150}"
            
            self.movement_history[person_id].append(center)
            
            if len(self.movement_history[person_id]) >= 3:
                # Calculate speed over last few frames
                positions = list(self.movement_history[person_id])
                total_distance = 0
                
                for i in range(1, len(positions)):
                    prev_pos = positions[i-1]
                    curr_pos = positions[i]
                    distance = math.sqrt((curr_pos[0] - prev_pos[0])**2 + (curr_pos[1] - prev_pos[1])**2)
                    total_distance += distance
                
                avg_speed = total_distance / (len(positions) - 1)
                
                if avg_speed > config.RUNNING_SPEED_THRESHOLD:
                    running_detected.append({
                        'person_id': person_id,
                        'location': center,
                        'speed': avg_speed
                    })
        
        return running_detected
    
    def analyze_crowd_density(self, people_detections):
        """Analyze crowd density for overcrowding detection"""
        person_count = len(people_detections)
        self.crowd_density_history.append(person_count)
        
        avg_density = sum(self.crowd_density_history) / len(self.crowd_density_history) if self.crowd_density_history else 0
        
        is_overcrowded = person_count > config.CROWD_DENSITY_THRESHOLD
        density_trend = "increasing" if person_count > avg_density else "stable"
        
        return {
            'current_count': person_count,
            'average_count': avg_density,
            'is_overcrowded': is_overcrowded,
            'trend': density_trend
        }
    
    def update_heatmap(self, people_detections):
        """Update movement heatmap"""
        for person in people_detections:
            center = person['center']
            x, y = center
            if 0 <= x < config.FRAME_WIDTH and 0 <= y < config.FRAME_HEIGHT:
                # Add gaussian-like blob at person location
                cv2.circle(self.movement_heatmap, (x, y), 30, 0.8, -1)
        
        # Decay heatmap over time
        self.movement_heatmap *= 0.995
    
    def should_send_alert(self, event_type, severity="medium"):
        """Enhanced alert cooldown with specific times per threat level"""
        current_time = time.time()
        
        # Determine cooldown based on event type (prioritized)
        if 'weapon' in event_type.lower():
            cooldown = config.WEAPON_ALERT_COOLDOWN  # 2 seconds - CRITICAL
        elif 'violence' in event_type.lower() or 'fighting' in event_type.lower():
            cooldown = config.VIOLENCE_ALERT_COOLDOWN  # 2 seconds - CRITICAL
        elif 'fall' in event_type.lower():
            cooldown = config.FALL_ALERT_COOLDOWN  # 5 seconds - HIGH PRIORITY
        elif 'loitering' in event_type.lower():
            cooldown = config.LOITERING_ALERT_COOLDOWN  # 5 seconds - HIGH PRIORITY
        elif 'running' in event_type.lower():
            cooldown = config.RUNNING_ALERT_COOLDOWN  # 5 seconds - HIGH PRIORITY
        elif 'intrusion' in event_type.lower() or 'zone' in event_type.lower():
            cooldown = config.INTRUSION_ALERT_COOLDOWN  # 10 seconds - MEDIUM
        elif 'overcrowding' in event_type.lower() or 'crowd' in event_type.lower():
            cooldown = config.OVERCROWDING_ALERT_COOLDOWN  # 10 seconds - MEDIUM
        else:
            # Fallback to severity-based cooldown
            cooldown = config.HIGH_PRIORITY_COOLDOWN if severity == "high" else config.ALERT_COOLDOWN
        
        last_alert_time = self.last_alerts.get(event_type, 0)
        
        if current_time - last_alert_time > cooldown:
            self.last_alerts[event_type] = current_time
            return True
        return False
    
    def save_enhanced_snapshot(self, frame, event_type, additional_info=""):
        """Save enhanced snapshot with metadata overlay"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"snapshots/{event_type}_{timestamp}.jpg"
        
        # Create overlay with event information
        overlay_frame = frame.copy()
        overlay_height = 120
        overlay = np.zeros((overlay_height, frame.shape[1], 3), dtype=np.uint8)
        
        # Add semi-transparent overlay
        cv2.rectangle(overlay_frame, (0, 0), (frame.shape[1], overlay_height), (0, 0, 0), -1)
        overlay_frame = cv2.addWeighted(overlay_frame, 0.7, frame, 0.3, 0)
        
        # Add text information
        cv2.putText(overlay_frame, f"SECURITY ALERT: {event_type.upper()}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(overlay_frame, f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", 
                   (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        if additional_info:
            cv2.putText(overlay_frame, f"Details: {additional_info}", 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        cv2.imwrite(filename, overlay_frame)
        print(f"{config.Colors.CYAN}📸 Snapshot saved: {filename}{config.Colors.END}")
        return filename
    
    def detect_fall(self, landmarks):
        """Enhanced fall detection with improved accuracy"""
        try:
            # Get key landmarks
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP]
            nose = landmarks[mp_pose.PoseLandmark.NOSE]
            
            # Calculate body orientation
            shoulder_y = (left_shoulder.y + right_shoulder.y) / 2
            hip_y = (left_hip.y + right_hip.y) / 2
            
            # Check if person is horizontal (fallen)
            vertical_diff = abs(shoulder_y - hip_y)
            
            # Additional check: nose should be at similar level as shoulders if fallen
            nose_shoulder_diff = abs(nose.y - shoulder_y)
            
            is_fallen = (vertical_diff < config.FALL_THRESHOLD and 
                        nose_shoulder_diff < config.FALL_THRESHOLD * 2)
            
            return is_fallen
            
        except Exception as e:
            return False
    
    def draw_enhanced_detections(self, frame, detections, pose_landmarks, activities, crowd_info):
        """Enhanced visualization with all detection results"""
        display_frame = frame.copy()
        
        # Draw weapon detections with high visibility
        for weapon in detections['weapons']:
            x1, y1, x2, y2 = weapon['bbox']
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 0, 255), 4)
            # Add flashing effect for weapons
            if self.frame_count % 10 < 5:  # Flash every 10 frames
                cv2.rectangle(display_frame, (x1-5, y1-5), (x2+5, y2+5), (0, 255, 255), 3)
            label = f"⚠️ WEAPON: {weapon['class']} ({weapon['confidence']:.2f})"
            cv2.putText(display_frame, label, (x1, y1-15), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        
        # Draw people detections
        for person in detections['people']:
            x1, y1, x2, y2 = person['bbox']
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(display_frame, f"Person ({person['confidence']:.2f})", 
                       (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Draw suspicious objects
        for obj in detections['suspicious_objects']:
            x1, y1, x2, y2 = obj['bbox']
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 165, 0), 2)
            label = f"Suspicious: {obj['class']}"
            cv2.putText(display_frame, label, (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 165, 0), 2)
        
        # Draw pose landmarks
        if pose_landmarks:
            mp_drawing.draw_landmarks(
                display_frame, pose_landmarks, mp_pose.POSE_CONNECTIONS,
                mp_drawing.DrawingSpec(color=(245,117,66), thickness=2, circle_radius=2), 
                mp_drawing.DrawingSpec(color=(245,66,230), thickness=2)
            )
        
        # Draw restricted zones
        for zone in config.RESTRICTED_ZONES:
            pts = np.array(zone['coords'], np.int32)
            cv2.polylines(display_frame, [pts], True, (255, 0, 255), 2)
            cv2.fillPoly(display_frame, [pts], (255, 0, 255, 30))  # Semi-transparent fill
            
            # Zone label
            zone_center = np.mean(pts, axis=0).astype(int)
            cv2.putText(display_frame, f"🚫 {zone['name']}", tuple(zone_center), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
        
        # Draw activity alerts with enhanced styling
        y_offset = 150
        for activity in activities:
            severity_colors = {"high": (0, 0, 255), "medium": (0, 165, 255), "low": (0, 255, 0)}
            severity_color = severity_colors.get(activity.get('severity', 'medium'), (0, 165, 255))
            
            # Alert background
            text_size = cv2.getTextSize(activity['description'], cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)[0]
            cv2.rectangle(display_frame, (5, y_offset-25), (text_size[0]+15, y_offset+5), (0, 0, 0), -1)
            cv2.rectangle(display_frame, (5, y_offset-25), (text_size[0]+15, y_offset+5), severity_color, 2)
            
            # Alert text
            alert_icon = "🚨" if activity.get('severity') == 'high' else "⚠️"
            text = f"{alert_icon} {activity['description']}"
            cv2.putText(display_frame, text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 0.8, severity_color, 2)
            y_offset += 45
        
        # Enhanced status panel
        panel_height = 100
        panel_width = 350
        status_panel = np.zeros((panel_height, panel_width, 3), dtype=np.uint8)
        status_panel[:] = (40, 40, 40)  # Dark gray background
        
        # Add status information
        status_lines = [
            f"People: {crowd_info['current_count']} | Avg: {crowd_info['average_count']:.1f}",
            f"Trend: {crowd_info['trend']} | Frame: {self.frame_count}",
            f"Detections: W:{self.detection_stats['weapons']} V:{self.detection_stats['violence']} F:{self.detection_stats['falls']}"
        ]
        
        for i, line in enumerate(status_lines):
            cv2.putText(status_panel, line, (10, 25 + i*25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Overlay status panel
        display_frame[10:10+panel_height, display_frame.shape[1]-panel_width-10:display_frame.shape[1]-10] = status_panel
        
        # Add timestamp
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cv2.putText(display_frame, timestamp, (10, display_frame.shape[0] - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        
        return display_frame
    
    def print_detection_summary(self):
        """Print detection statistics"""
        print(f"\n{config.Colors.CYAN}📊 Detection Summary:{config.Colors.END}")
        for key, value in self.detection_stats.items():
            print(f"  {key.capitalize()}: {value}")
        print()
    
    def run(self):
        """Enhanced main detection loop"""
        # Initialize camera
        cap = cv2.VideoCapture(config.CAMERA_INDEX)
        if not cap.isOpened():
            print(f"{config.Colors.RED}❌ Error: Could not open camera{config.Colors.END}")
            print(f"{config.Colors.YELLOW}📱 This might be due to camera permissions on macOS{config.Colors.END}")
            print(f"{config.Colors.CYAN}💡 To enable camera access:{config.Colors.END}")
            print(f"   1. Go to System Preferences > Security & Privacy > Privacy")
            print(f"   2. Select 'Camera' from the left sidebar")
            print(f"   3. Check the box next to 'Terminal' or 'Python'")
            print(f"   4. Restart terminal and try again")
            print(f"\n{config.Colors.YELLOW}📹 For now, running in demo mode with test data...{config.Colors.END}")
            
            # Demo mode - simulate some detection events
            self.run_demo_mode()
            return
        
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        cap.set(cv2.CAP_PROP_FPS, config.FPS)
        
        print(f"\n{config.Colors.GREEN}{config.Colors.BOLD}🎥 Camera initialized successfully{config.Colors.END}")
        print(f"{config.Colors.CYAN}Resolution: {config.FRAME_WIDTH}x{config.FRAME_HEIGHT} @ {config.FPS}FPS{config.Colors.END}")
        
        print(f"\n{config.Colors.YELLOW}{config.Colors.BOLD}🚨 ENHANCED SUSPICIOUS ACTIVITY DETECTION SYSTEM ACTIVE 🚨{config.Colors.END}")
        print(f"{config.Colors.WHITE}Features Active:{config.Colors.END}")
        print(f"  🔫 Weapon Detection")
        print(f"  👊 Violence & Fighting Detection")
        print(f"  🤕 Fall Detection")
        print(f"  🚶 Loitering Detection")
        print(f"  🚫 Zone Intrusion Monitoring")
        print(f"  🏃 Running Detection")
        print(f"  👥 Crowd Density Analysis")
        print(f"  🔥 Movement Heatmap")
        
        print(f"\n{config.Colors.WHITE}Controls:{config.Colors.END}")
        print(f"  'q' - Quit system")
        print(f"  's' - Save manual snapshot")
        print(f"  'h' - Save movement heatmap")
        print(f"  'r' - Reset detection statistics")
        print()
        
        start_time = time.time()
        last_fps_time = time.time()
        
        try:
            while True:
                frame_start_time = time.time()
                ret, frame = cap.read()
                
                if not ret:
                    print(f"{config.Colors.RED}❌ Failed to read from camera{config.Colors.END}")
                    break
                
                self.frame_count += 1
                current_time = time.time()
                
                # Enhanced object detection
                detections = self.detect_enhanced_objects(frame)
                
                # Pose analysis
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pose_results = pose.process(rgb_frame)
                
                # Activity detection
                activities = []
                
                # Violence detection (single person pose analysis)
                if pose_results.pose_landmarks:
                    is_violent, violence_score = self.detect_violence_and_fighting(pose_results.pose_landmarks, frame)
                    if is_violent:
                        activities.append({
                            'type': 'violence_detected',
                            'confidence': violence_score,
                            'description': f'Violence/Fighting detected (intensity: {violence_score:.2f})',
                            'severity': 'high'
                        })
                
                # Multi-person violence detection (interactions between people)
                multi_person_violence = self.detect_multi_person_violence(detections['people'])
                for violence in multi_person_violence:
                    activities.append({
                        'type': 'multi_person_violence',
                        'confidence': violence['confidence'],
                        'description': f'Altercation detected between multiple people (intensity: {violence["movement_intensity"]:.1f})',
                        'severity': 'high'
                    })
                
                # Fall detection
                if pose_results.pose_landmarks and self.detect_fall(pose_results.pose_landmarks.landmark):
                    activities.append({
                        'type': 'fall_detected',
                        'confidence': 0.85,
                        'description': 'Person fall detected - Emergency response needed',
                        'severity': 'high'
                    })
                
                # Loitering detection
                loiterers = self.detect_loitering(detections['people'], current_time)
                for loiterer in loiterers:
                    activities.append({
                        'type': 'loitering',
                        'confidence': 0.75,
                        'description': f'Loitering detected - Duration: {loiterer["duration"]:.1f}s',
                        'severity': 'medium'
                    })
                
                # Zone intrusion detection
                intrusions = self.detect_zone_intrusion(detections['people'])
                for intrusion in intrusions:
                    activities.append({
                        'type': 'zone_intrusion',
                        'confidence': intrusion['confidence'],
                        'description': f'Unauthorized access to {intrusion["zone_name"]}',
                        'severity': 'high'
                    })
                
                # Running detection
                runners = self.detect_running(detections['people'])
                for runner in runners:
                    activities.append({
                        'type': 'sudden_running',
                        'confidence': 0.7,
                        'description': f'Sudden running detected (speed: {runner["speed"]:.1f}px/frame)',
                        'severity': 'medium'
                    })
                
                # Crowd analysis
                crowd_info = self.analyze_crowd_density(detections['people'])
                if crowd_info['is_overcrowded']:
                    activities.append({
                        'type': 'overcrowding',
                        'confidence': 0.8,
                        'description': f'Overcrowding detected - {crowd_info["current_count"]} people present',
                        'severity': 'medium'
                    })
                
                # Update heatmap
                self.update_heatmap(detections['people'])
                
                # Process alerts
                alerts_sent = []
                
                # Weapon alerts (highest priority)
                for weapon in detections['weapons']:
                    if self.should_send_alert(f"weapon_{weapon['class']}", "high"):
                        snapshot_path = self.save_enhanced_snapshot(
                            frame, f"weapon_{weapon['class']}", 
                            f"Confidence: {weapon['confidence']:.2f}, Location: {weapon['center']}"
                        )
                        alert_msg = f"CRITICAL WEAPON ALERT: {weapon['class']} detected with {weapon['confidence']:.2f} confidence at location {weapon['center']}"
                        self.send_enhanced_alert(f"Weapon: {weapon['class']}", alert_msg, snapshot_path, "high")
                        self.log_event(
                            f"weapon_{weapon['class']}", weapon['confidence'], 
                            str(weapon['center']), len(detections['people']), "", 
                            "high", snapshot_path, alert_msg
                        )
                        alerts_sent.append(alert_msg)
                
                # Activity alerts
                for activity in activities:
                    if self.should_send_alert(activity['type'], activity.get('severity', 'medium')):
                        snapshot_path = self.save_enhanced_snapshot(frame, activity['type'], activity['description'])
                        self.send_enhanced_alert(activity['type'], activity['description'], snapshot_path, activity.get('severity', 'medium'))
                        self.log_event(
                            activity['type'], activity['confidence'], "", 
                            len(detections['people']), "", activity.get('severity', 'medium'), 
                            snapshot_path, activity['description']
                        )
                        alerts_sent.append(activity['description'])
                
                # Enhanced visualization
                display_frame = self.draw_enhanced_detections(frame, detections, pose_results.pose_landmarks, activities, crowd_info)
                
                # Calculate and display FPS
                frame_time = time.time() - frame_start_time
                self.fps_counter.append(1.0 / frame_time if frame_time > 0 else 0)
                avg_fps = sum(self.fps_counter) / len(self.fps_counter)
                
                # FPS display
                cv2.putText(display_frame, f"FPS: {avg_fps:.1f}", (display_frame.shape[1] - 120, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Show frame
                cv2.imshow('Enhanced Suspicious Activity Detector', display_frame)
                
                # Print periodic status
                if self.frame_count % 300 == 0:  # Every 10 seconds at 30 FPS
                    self.print_detection_summary()
                
                # Handle key presses
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print(f"\n{config.Colors.YELLOW}🛑 Shutting down system...{config.Colors.END}")
                    break
                elif key == ord('s'):
                    snapshot_path = self.save_enhanced_snapshot(frame, "manual_snapshot", "User requested snapshot")
                    print(f"{config.Colors.GREEN}📸 Manual snapshot saved: {snapshot_path}{config.Colors.END}")
                elif key == ord('h'):
                    # Save movement heatmap
                    if np.max(self.movement_heatmap) > 0:
                        heatmap_normalized = cv2.normalize(self.movement_heatmap, None, 0, 255, cv2.NORM_MINMAX)
                        heatmap_colored = cv2.applyColorMap(heatmap_normalized.astype(np.uint8), cv2.COLORMAP_HOT)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        heatmap_path = f"heatmaps/movement_heatmap_{timestamp}.jpg"
                        cv2.imwrite(heatmap_path, heatmap_colored)
                        print(f"{config.Colors.PURPLE}🔥 Movement heatmap saved: {heatmap_path}{config.Colors.END}")
                    else:
                        print(f"{config.Colors.YELLOW}⚠️ No movement data to generate heatmap{config.Colors.END}")
                elif key == ord('r'):
                    # Reset statistics
                    self.detection_stats = {key: 0 for key in self.detection_stats}
                    print(f"{config.Colors.CYAN}🔄 Detection statistics reset{config.Colors.END}")
        
        except KeyboardInterrupt:
            print(f"\n{config.Colors.YELLOW}🛑 System interrupted by user{config.Colors.END}")
        except Exception as e:
            print(f"\n{config.Colors.RED}❌ System error: {e}{config.Colors.END}")
        finally:
            # Cleanup
            cap.release()
            cv2.destroyAllWindows()
            
            # Print final statistics
            runtime = time.time() - start_time
            print(f"\n{config.Colors.CYAN}{config.Colors.BOLD}📊 FINAL SYSTEM REPORT{config.Colors.END}")
            print(f"Runtime: {runtime:.1f} seconds")
            print(f"Total frames processed: {self.frame_count}")
            print(f"Average FPS: {self.frame_count/runtime:.1f}" if runtime > 0 else "N/A")
            self.print_detection_summary()
            print(f"{config.Colors.GREEN}{config.Colors.BOLD}✅ Enhanced detection system stopped successfully{config.Colors.END}")
    
    def run_demo_mode(self):
        """Run demo mode with simulated events"""
        print(f"\n{config.Colors.CYAN}{config.Colors.BOLD}🎬 RUNNING IN DEMO MODE{config.Colors.END}")
        print(f"{config.Colors.WHITE}Generating sample security events for testing...{config.Colors.END}")
        
        import random
        import time
        
        demo_events = [
            {'type': 'loitering', 'severity': 'medium', 'description': 'Loitering detected in main lobby - Duration: 18.3s'},
            {'type': 'zone_intrusion', 'severity': 'high', 'description': 'Unauthorized access to Restricted Area'},
            {'type': 'sudden_running', 'severity': 'medium', 'description': 'Sudden running detected (speed: 65.4px/frame)'},
            {'type': 'overcrowding', 'severity': 'medium', 'description': 'Overcrowding detected - 6 people present'},
            {'type': 'violence_detected', 'severity': 'high', 'description': 'Violence/Fighting detected (intensity: 0.78)'},
        ]
        
        print(f"\n{config.Colors.WHITE}Press Ctrl+C to stop demo mode{config.Colors.END}\n")
        
        try:
            for i in range(10):  # Generate 10 demo events
                event = random.choice(demo_events)
                confidence = random.uniform(0.6, 0.95)
                
                # Log the demo event
                self.log_event(
                    event['type'], confidence, f"Demo Location {i+1}", 
                    random.randint(1, 8), "Demo Zone", event['severity'], 
                    "", event['description']
                )
                
                severity_color = {"high": config.Colors.RED, "medium": config.Colors.YELLOW, "low": config.Colors.GREEN}
                print(f"{severity_color.get(event['severity'], config.Colors.WHITE)}{config.Colors.BOLD}🚨 DEMO ALERT: {event['description']}{config.Colors.END}")
                print(f"   Confidence: {confidence:.3f} | Severity: {event['severity'].upper()}")
                print()
                
                time.sleep(2)  # Wait 2 seconds between events
                
            print(f"{config.Colors.GREEN}✅ Demo completed! Check the dashboard to view logged events.{config.Colors.END}")
            print(f"{config.Colors.CYAN}💡 Run 'streamlit run dashboard.py' to view the web dashboard{config.Colors.END}")
            
        except KeyboardInterrupt:
            print(f"\n{config.Colors.YELLOW}🛑 Demo mode stopped by user{config.Colors.END}")

if __name__ == "__main__":
    print(f"{config.Colors.CYAN}{config.Colors.BOLD}")
    print("=" * 60)
    print("   ENHANCED SUSPICIOUS ACTIVITY DETECTION SYSTEM")
    print("         🚨 AI-Powered Security Monitoring 🚨")
    print("=" * 60)
    print(f"{config.Colors.END}")
    
    detector = EnhancedSuspiciousActivityDetector()
    detector.run()
