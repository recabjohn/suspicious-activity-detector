#!/usr/bin/env python3
"""
Check the latest message status
"""

from twilio.rest import Client
from dotenv import load_dotenv
import os
import time

load_dotenv()

TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")

# New message SID from test
MESSAGE_SID = "SMd7e2d689e7ccb68f2c4bd0eb26f1ad39"

print("🔍 Checking message delivery status...")
print(f"📱 Message SID: {MESSAGE_SID}")
print()

client = Client(TWILIO_SID, TWILIO_TOKEN)

# Check status multiple times with delay
for i in range(3):
    message = client.messages(MESSAGE_SID).fetch()
    
    print(f"Check #{i+1}:")
    print(f"   Status: {message.status}")
    print(f"   Error Code: {message.error_code or 'None'}")
    print(f"   Error Message: {message.error_message or 'None'}")
    
    if message.status == 'delivered':
        print()
        print("✅ MESSAGE DELIVERED SUCCESSFULLY!")
        print("📱 Check your phone now!")
        break
    elif message.status == 'sent':
        print("   📤 Message sent to carrier, waiting for delivery...")
    elif message.status == 'failed' or message.status == 'undelivered':
        print()
        print(f"❌ Message failed with status: {message.status}")
        if message.error_code:
            print(f"   Error: {message.error_code} - {message.error_message}")
        break
    
    if i < 2:
        print("   ⏳ Waiting 3 seconds...")
        print()
        time.sleep(3)

print()
print("📊 Final Status:", message.status)
