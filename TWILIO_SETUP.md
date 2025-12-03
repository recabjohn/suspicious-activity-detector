# 🚨 Twilio SMS Alert Setup Guide

## What is Twilio?
Twilio is a reliable cloud communications platform that allows you to send SMS, make calls, and more. It works worldwide including India.

## Step-by-Step Setup

### 1. Create a Twilio Account
1. Go to [https://www.twilio.com/try-twilio](https://www.twilio.com/try-twilio)
2. Sign up for a **FREE trial account**
3. Verify your email and phone number
4. You'll get **$15-$20 in free credits** to test!

### 2. Get Your Twilio Credentials

#### A. Get Account SID and Auth Token
1. After signing in, go to your [Twilio Console Dashboard](https://console.twilio.com/)
2. You'll see:
   - **Account SID** (starts with AC...)
   - **Auth Token** (click to reveal)
3. Copy both values

#### B. Get a Twilio Phone Number
1. In the Twilio Console, go to **Phone Numbers** → **Manage** → **Buy a number**
2. For trial accounts: Select your country (India or US)
3. Choose a number with **SMS capability**
4. Click **Buy** (it's free for trial!)
5. Copy your Twilio phone number (format: +1234567890)

### 3. Verify Your Phone Number (Trial Accounts)
⚠️ **Important**: Trial accounts can only send SMS to verified numbers!

1. Go to **Phone Numbers** → **Manage** → **Verified Caller IDs**
2. Click **Add a new number** (the red + button)
3. Enter your phone number: `+917010419139`
4. You'll receive a verification code via SMS
5. Enter the code to verify

### 4. Update Your .env File

Open `.env` file and update the Twilio section:

```env
# Twilio SMS Configuration
TWILIO_ENABLED=true
TWILIO_SID=your_account_sid_from_twilio_console  # Your Account SID
TWILIO_TOKEN=your_auth_token_from_twilio_console # Your Auth Token
TWILIO_FROM=+1XXXXXXXXXX                         # Your Twilio phone number
TWILIO_TO=+1XXXXXXXXXX                           # Your verified phone number
```

### 5. Restart the Application

```bash
# Stop the current application (press 'q' or Ctrl+C)
# Then restart:
source venv/bin/activate
python3 main.py
```

## 📱 How It Works

When the system detects suspicious activity:
1. Fast2SMS sends an alert (if configured)
2. **Twilio sends an SMS backup alert** (more reliable!)
3. Email notification is sent (if configured)
4. Telegram message is sent (if configured)

## 💰 Pricing (After Free Trial)

- **SMS to India**: ~$0.0645 per message (~₹5.40)
- **SMS to US/Canada**: ~$0.0079 per message
- Free trial gives you $15-20 in credits (200-300 messages!)

## 🔧 Testing

1. Make sure `TWILIO_ENABLED=true` in `.env`
2. Run the detector
3. Trigger a detection (show a weapon to camera, or simulate violence)
4. You should receive an SMS on your verified phone!

## 🐛 Troubleshooting

### Error: "Unable to create record: The number is unverified"
**Solution**: You need to verify your phone number in Twilio Console (see Step 3 above)

### Error: "Authenticate"
**Solution**: Double-check your Account SID and Auth Token are correct

### Error: "Invalid 'To' phone number"
**Solution**: Make sure the phone number includes country code: `+917010419139`

### Error: "The 'From' number is not a valid phone number"
**Solution**: Use the exact number you got from Twilio, including the +

## 📚 Additional Resources

- [Twilio Console](https://console.twilio.com/)
- [Twilio SMS Pricing](https://www.twilio.com/sms/pricing/in)
- [Twilio Python Documentation](https://www.twilio.com/docs/libraries/python)

## 🎯 Quick Test Command

To quickly test if Twilio is working, you can run this Python snippet:

```python
from twilio.rest import Client
from dotenv import load_dotenv
import os

load_dotenv()

client = Client(os.getenv("TWILIO_SID"), os.getenv("TWILIO_TOKEN"))
message = client.messages.create(
    body="🚨 Test Alert: Twilio SMS is working!",
    from_=os.getenv("TWILIO_FROM"),
    to=os.getenv("TWILIO_TO")
)
print(f"✅ Message sent! SID: {message.sid}")
```

Save this as `test_twilio.py` and run:
```bash
source venv/bin/activate
python3 test_twilio.py
```

---

**Need Help?** Open an issue or check the Twilio documentation!
