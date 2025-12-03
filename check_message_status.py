#!/usr/bin/env python3
"""
Check Twilio Message Status
This script checks the delivery status of a specific SMS message.
"""

from twilio.rest import Client
from dotenv import load_dotenv
import os
import sys

# Load environment variables
load_dotenv()

print("🔍 Twilio Message Status Checker")
print("=" * 60)

# Get Twilio credentials
TWILIO_SID = os.getenv("TWILIO_SID")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN")

if not all([TWILIO_SID, TWILIO_TOKEN]):
    print("❌ Error: Missing Twilio credentials")
    sys.exit(1)

# Message SID to check
MESSAGE_SID = "SMaa75ec5551c2b89cafa523acea3d9f32"

try:
    print(f"📱 Checking message: {MESSAGE_SID}")
    print()
    
    # Create Twilio client
    client = Client(TWILIO_SID, TWILIO_TOKEN)
    
    # Fetch the message
    message = client.messages(MESSAGE_SID).fetch()
    
    print("📊 Message Details:")
    print(f"   From: {message.from_}")
    print(f"   To: {message.to}")
    print(f"   Status: {message.status}")
    print(f"   Direction: {message.direction}")
    print(f"   Date Created: {message.date_created}")
    print(f"   Date Updated: {message.date_updated}")
    print(f"   Date Sent: {message.date_sent}")
    print(f"   Price: {message.price} {message.price_unit}")
    print(f"   Error Code: {message.error_code}")
    print(f"   Error Message: {message.error_message}")
    print()
    
    # Interpret status
    status_info = {
        'queued': '⏳ Message is queued and waiting to be sent',
        'sending': '📤 Message is currently being sent',
        'sent': '✅ Message was sent to carrier (delivery pending)',
        'delivered': '✅ Message was delivered successfully!',
        'undelivered': '❌ Message failed to deliver',
        'failed': '❌ Message failed to send',
        'receiving': '📥 Message is being received',
        'received': '📬 Message was received'
    }
    
    print("🔍 Status Explanation:")
    print(f"   {status_info.get(message.status, 'Unknown status')}")
    print()
    
    # Check for errors
    if message.error_code:
        print("⚠️ ERROR DETECTED:")
        print(f"   Error Code: {message.error_code}")
        print(f"   Error Message: {message.error_message}")
        print()
        
        # Common error codes
        error_solutions = {
            21211: "Invalid 'To' phone number. Check the number format (+917010419139)",
            21408: "Permission to send SMS has not been enabled for your region",
            21610: "Message blocked because number is unverified (Trial account)",
            30003: "Phone number is unreachable",
            30004: "Message blocked by carrier",
            30005: "Unknown destination handset",
            30006: "Landline or unreachable carrier",
            21614: "Valid mobile number required"
        }
        
        if message.error_code in error_solutions:
            print("💡 Solution:")
            print(f"   {error_solutions[message.error_code]}")
            print()
    
    # Provide next steps based on status
    if message.status == 'queued':
        print("⏰ Next Steps:")
        print("   - Message is queued, should be sent soon")
        print("   - Wait 1-2 minutes and check again")
        print("   - Run: python3 check_message_status.py")
        
    elif message.status == 'sent':
        print("📱 Next Steps:")
        print("   - Message was sent to carrier")
        print("   - Should arrive within 1-5 minutes")
        print("   - Check your phone's SMS app")
        print("   - If not received after 10 minutes, number may be invalid")
        
    elif message.status == 'undelivered' or message.status == 'failed':
        print("🔧 Troubleshooting:")
        print("   1. Verify phone number is correct: +917010419139")
        print("   2. Check if number is verified in Twilio Console:")
        print("      https://console.twilio.com/us1/develop/phone-numbers/manage/verified")
        print("   3. For trial accounts, you MUST verify the recipient number")
        print("   4. Make sure the number can receive SMS (not landline)")
        
    elif message.status == 'delivered':
        print("✅ Message was delivered successfully!")
        print("   If you still don't see it, check:")
        print("   - Spam/Junk folder in your SMS app")
        print("   - Message filtering settings")
        print("   - Do Not Disturb mode")
    
    print()
    print(f"📝 Full Message Body:")
    print(f"   {message.body[:200]}...")
    
except Exception as e:
    print(f"❌ Error checking message status:")
    print(f"   {str(e)}")
    print()
    print("💡 This might mean:")
    print("   - Message SID is incorrect")
    print("   - You don't have permission to view this message")
    print("   - Twilio credentials are wrong")
    sys.exit(1)
