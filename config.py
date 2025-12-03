import os
from dotenv import load_dotenv
import numpy as np

load_dotenv()

# Camera settings for MacBook
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FPS = 30

# Detection thresholds
WEAPON_CONFIDENCE = 0.30  # Lowered from 0.4 for better sensitivity (catches more weapons)
POSE_CONFIDENCE = 0.5
PERSON_CONFIDENCE = 0.6
WEAPON_NMS_THRESHOLD = 0.45  # Non-maximum suppression for overlapping detections
WEAPON_IOU_THRESHOLD = 0.5   # Intersection over Union threshold

# Activity detection thresholds
FALL_THRESHOLD = 0.15
LOITERING_TIME_THRESHOLD = 15  # seconds (reduced for testing)
RUNNING_SPEED_THRESHOLD = 50   # pixels per frame

# Enhanced violence detection thresholds
FIGHTING_MOVEMENT_THRESHOLD = 0.2   # Lowered for better sensitivity (was 0.3)
VIOLENCE_THRESHOLD = 0.4            # Lowered for better sensitivity (was 0.5)
PUNCH_SPEED_THRESHOLD = 0.4         # Minimum speed for punch detection
KICK_SPEED_THRESHOLD = 0.35         # Minimum speed for kick detection
VIOLENCE_FRAME_WINDOW = 10          # Number of frames to analyze
VIOLENCE_CONFIRMATION_FRAMES = 3    # Consecutive frames needed to confirm
PROXIMITY_THRESHOLD = 0.3           # Distance threshold for people interaction (normalized)
AGGRESSIVE_POSE_THRESHOLD = 0.6     # Threshold for aggressive stance detection

CROWD_DENSITY_THRESHOLD = 4    # people per frame

# Hand tracking and weapon-in-hand detection thresholds
HAND_DETECTION_CONFIDENCE = 0.5     # Confidence for hand detection
HAND_TRACKING_CONFIDENCE = 0.4      # Lower threshold for tracking existing hands
WEAPON_IN_HAND_DISTANCE = 150       # Max distance (pixels) between weapon and hand
THREATENING_GESTURE_THRESHOLD = 0.7 # Threshold for threatening pose detection
WEAPON_POINTING_ANGLE_THRESHOLD = 30 # Degrees for weapon pointing detection

# Enhanced human pose detection
POSE_LANDMARKS_CONFIDENCE = 0.5     # Minimum confidence for pose landmarks
HAND_LANDMARKS_CONFIDENCE = 0.5     # Minimum confidence for hand landmarks
FACE_DETECTION_CONFIDENCE = 0.6     # Minimum confidence for face detection
BODY_LANGUAGE_ANALYSIS = True       # Enable body language analysis

# Gesture recognition thresholds
FIST_CLOSURE_THRESHOLD = 0.7        # How closed fingers need to be for fist
POINTING_GESTURE_THRESHOLD = 0.8    # Threshold for pointing detection
GRABBING_GESTURE_THRESHOLD = 0.75   # Threshold for grabbing motion
HAND_RAISED_THRESHOLD = 0.3         # Y-position threshold for raised hand (lower = higher)

# Human tracking improvements
PERSON_TRACKING_IOU_THRESHOLD = 0.5 # IOU for tracking same person
PERSON_ID_MAX_FRAMES_MISSING = 30   # Max frames person can be missing before new ID
SKELETON_SMOOTHING_WINDOW = 5       # Frames for skeleton smoothing

# Multi-modal threat assessment weights
THREAT_WEIGHT_WEAPON = 0.4          # Weight for weapon detection
THREAT_WEIGHT_VIOLENCE = 0.3        # Weight for violent behavior
THREAT_WEIGHT_PROXIMITY = 0.2       # Weight for person proximity
THREAT_WEIGHT_GESTURE = 0.1         # Weight for threatening gestures
COMBINED_THREAT_THRESHOLD = 0.65    # Threshold for combined threat alert

# Zone monitoring disabled - focus on violence and weapon detection
RESTRICTED_ZONES = []

# Alert settings - Prioritized cooldown times based on threat level
# 🚨 CRITICAL THREATS (Immediate response - 2 second cooldown)
WEAPON_ALERT_COOLDOWN = 2        # Weapons detected
VIOLENCE_ALERT_COOLDOWN = 2      # Violence/Fighting detected

# ⚠️ HIGH PRIORITY (5 second cooldown)
FALL_ALERT_COOLDOWN = 5          # Fall detected
LOITERING_ALERT_COOLDOWN = 5     # Loitering detected
RUNNING_ALERT_COOLDOWN = 5       # Sudden running detected

# ℹ️ MEDIUM PRIORITY (10 second cooldown)
INTRUSION_ALERT_COOLDOWN = 10    # Zone intrusion
OVERCROWDING_ALERT_COOLDOWN = 10 # Overcrowding detected

# Legacy settings (for backward compatibility)
ALERT_COOLDOWN = 5               # Default cooldown
HIGH_PRIORITY_COOLDOWN = 2       # High priority events

# SMS settings (Simple Method)
SMS_ENABLED = os.getenv("SMS_ENABLED", "false").lower() == "true"
SMS_TO = os.getenv("SMS_TO", "")
SMS_SERVICE = os.getenv("SMS_SERVICE", "textbelt")
SMS_API_KEY = os.getenv("SMS_API_KEY", "textbelt")

# Legacy Twilio settings (kept for compatibility)
TWILIO_ENABLED = os.getenv("TWILIO_ENABLED", "false").lower() == "true"
TWILIO_SID = os.getenv("TWILIO_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN", "")
TWILIO_FROM = os.getenv("TWILIO_FROM", "")
TWILIO_TO = os.getenv("TWILIO_TO", "")



# Suspicious object classes (COCO dataset labels + custom additions)
# Enhanced weapon classes based on OD-WeaponDetection research
WEAPON_CLASSES = [
    # Firearms
    "knife", "scissors", "baseball bat", "gun", "pistol", "rifle", "firearm",
    # Blunt objects that can be weapons
    "hammer", "axe", "bat", "stick", "club", 
    # Sharp objects
    "sword", "blade", "dagger",
    # Tools that can be weaponized
    "wrench", "crowbar", "screwdriver"
]

# Objects to distinguish from weapons (reduce false positives)
BENIGN_OBJECTS = [
    "cell phone", "smartphone", "remote", "wallet", "purse",
    "book", "bottle", "cup", "fork", "spoon"
]

# Objects that could be weapons or need monitoring
SUSPICIOUS_OBJECTS = ["backpack", "suitcase", "handbag", "bottle", "umbrella", "bag"]

# Hand-held object detection (helps identify if person is holding something)
HANDHELD_OBJECTS = ["cell phone", "bottle", "umbrella", "book", "remote", "cup"]

CROWD_OBJECTS = ["person"]

# Activity classes for enhanced detection
VIOLENCE_KEYWORDS = ["fighting", "assault", "violence", "attack"]
THEFT_KEYWORDS = ["stealing", "robbery", "shoplifting", "burglary"]

# Console colors for better output
class Colors:
    RED = '\033[91m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

# Directory paths
MODELS_DIR = 'models'
SNAPSHOTS_DIR = 'snapshots'
LOGS_DIR = 'logs'
HEATMAPS_DIR = 'heatmaps'
STATIC_DIR = 'static'
