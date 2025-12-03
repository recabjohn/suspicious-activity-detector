#!/usr/bin/env python3
"""
Enhanced Suspicious Activity Detection System
Setup and Installation Script
"""

import os
import subprocess
import sys
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"📦 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error during {description}: {e}")
        print(f"Output: {e.output}")
        return False

def setup_project():
    """Set up the project environment"""
    print("🚀 Setting up Enhanced Suspicious Activity Detection System...\n")
    
    # Create project directories
    directories = ["models", "snapshots", "logs", "heatmaps", "reports", "static"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"📁 Created directory: {directory}")
    
    # Check Python version
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print("❌ Python 3.8 or higher is required")
        return False
    
    print(f"✅ Python version: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Install requirements
    if not run_command("pip install -r requirements.txt", "Installing Python packages"):
        return False
    
    # Download YOLO weights (will be done automatically on first run)
    print("📥 YOLO weights will be downloaded automatically on first run")
    
    # Create .env file if it doesn't exist
    if not os.path.exists(".env"):
        with open(".env", "w") as f:
            f.write("""# Enhanced Suspicious Activity Detector Configuration
# Copy this file to .env and configure your settings

# Twilio SMS Configuration
TWILIO_ENABLED=false
TWILIO_SID=your_twilio_sid_here
TWILIO_TOKEN=your_twilio_token_here
TWILIO_FROM=+1234567890
TWILIO_TO=+0987654321

# Email Configuration
EMAIL_ENABLED=false
EMAIL_FROM=your_email@gmail.com
EMAIL_PASSWORD=your_app_password_here
EMAIL_TO=security@company.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587

# Telegram Configuration
TELEGRAM_ENABLED=false
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
""")
        print("📄 Created .env configuration file")
    
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next steps:")
    print("1. Configure your alert settings in the .env file")
    print("2. Run: python main.py (to start detection)")
    print("3. Run: streamlit run dashboard.py (to start dashboard)")
    print("4. Press 'q' in the detection window to quit")
    
    return True

if __name__ == "__main__":
    success = setup_project()
    if not success:
        sys.exit(1)
