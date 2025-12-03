# 📱 SMS Alert Format Reference

## Twilio Trial Account Compatible Messages
All messages are under 160 characters to ensure single-segment delivery on trial accounts.

---

## 🚨 CRITICAL THREATS (2-second cooldown)

### Weapon Detection
```
🚨 WEAPON ALERT!
KNIFE detected at 23:45:12
Immediate action required!
```
**Variants:** KNIFE, GUN, BAT, SCISSORS, PISTOL, RIFLE

**Triggered by:** Any weapon detected by YOLO model  
**Character count:** ~65 chars  
**Delivery:** Instant

---

### Violence/Fighting Detection
```
🚨 VIOLENCE DETECTED!
Fighting/assault at 23:45:12
Check camera now!
```

**Triggered by:** AI pose analysis detecting aggressive movements  
**Character count:** ~62 chars  
**Delivery:** Instant

---

## ⚠️ HIGH PRIORITY (5-second cooldown)

### Fall Detection
```
⚠️ PERSON DOWN!
Fall detected at 23:45:12
Emergency response needed
```

**Triggered by:** Person in horizontal position detected  
**Character count:** ~63 chars  
**Use case:** Medical emergency, elderly care

---

### Loitering Detection
```
⚠️ LOITERING ALERT
Suspicious activity at 23:45:12
Monitor area closely
```

**Triggered by:** Person stationary for 15+ seconds  
**Character count:** ~62 chars  
**Use case:** Security monitoring, theft prevention

---

### Running Detection
```
⚠️ RUNNING DETECTED
Sudden movement at 23:45:12
Possible chase or panic
```

**Triggered by:** Rapid movement exceeding speed threshold  
**Character count:** ~60 chars  
**Use case:** Theft, emergency situations

---

## ℹ️ MEDIUM PRIORITY (10-second cooldown)

### Zone Intrusion
```
🚫 ZONE BREACH!
Unauthorized access at 23:45:12
Restricted area violated
```

**Triggered by:** Person enters restricted zone  
**Character count:** ~64 chars  
**Use case:** Secure area monitoring

---

### Overcrowding Detection
```
👥 OVERCROWDING!
Too many people at 23:45:12
Capacity exceeded
```

**Triggered by:** More than 4 people detected  
**Character count:** ~58 chars  
**Use case:** COVID protocols, fire safety

---

## 📊 Message Format Details

### Structure
```
[EMOJI] [EVENT TYPE]
[Description] at [TIME]
[Action Required]
```

### Key Features
- ✅ **Multi-line** for readability
- ✅ **Timestamp** for tracking (HH:MM:SS)
- ✅ **Action hint** for quick response
- ✅ **Emoji** for quick identification
- ✅ **Under 160 chars** = single SMS segment

### Character Limits
- **Trial Account:** 160 chars/segment
- **Our Messages:** 58-65 chars
- **Safety Buffer:** ~95 chars remaining
- **Cost:** FREE on trial (within limits)

---

## 📱 SMS Delivery Timeline

### Weapon/Violence (Critical)
```
Detection → 0 sec → SMS Sent
           2 sec → Next alert allowed
```

### Fall/Loiter/Run (High Priority)
```
Detection → 0 sec → SMS Sent
           5 sec → Next alert allowed
```

### Intrusion/Crowd (Medium Priority)
```
Detection → 0 sec → SMS Sent
          10 sec → Next alert allowed
```

---

## 🔧 How to Customize

Edit `main.py` - `send_sms()` function to modify messages:

```python
# Example: Add location info
sms_message = f"🚨 WEAPON ALERT!\nKNIFE at {timestamp}\nLocation: Front Door\nAction required!"

# Example: Add confidence
sms_message = f"🚨 VIOLENCE DETECTED!\nConfidence: 87%\nAt {timestamp}\nCheck now!"

# Example: Shorter for more segments
sms_message = f"🚨 WEAPON at {timestamp}!"
```

**Remember:** Keep under 160 chars to avoid multi-segment charges!

---

## 💰 Cost Calculator

### Trial Account
- **Free Credits:** $15-20
- **SMS to India:** ~$0.065/msg
- **Total Free SMS:** ~230-300 messages
- **With our cooldowns:**
  - Critical (2s): 1,800 max/hour = $117/hr
  - High (5s): 720 max/hour = $47/hr
  - Medium (10s): 360 max/hour = $23/hr

### Real-World Usage
- **Normal monitoring:** 10-20 alerts/day = $0.65-1.30/day
- **Active incident:** 50 alerts/hour = $3.25/hour
- **Trial credits last:** 15-30 days typical usage

---

## 📞 Receiving SMS Example

When you get an alert on your phone:

```
+12182504310                    23:45:12

🚨 WEAPON ALERT!
KNIFE detected at 23:45:12
Immediate action required!
```

**What to do:**
1. ✅ Check security camera feed
2. ✅ Verify the alert visually
3. ✅ Take appropriate action
4. ✅ Log incident if needed

---

## 🎯 Best Practices

### DO ✅
- Keep messages under 160 characters
- Include timestamp for logging
- Use emojis for quick recognition
- Add action hints
- Test regularly

### DON'T ❌
- Exceed 160 chars (costs more)
- Remove timestamps
- Make messages too vague
- Ignore cooldown periods
- Send test SMS too frequently

---

## 🔍 Troubleshooting

### "Message too long" error
- Check message length
- Remove extra text
- Use abbreviations

### "Not receiving SMS"
- Verify number in Twilio Console
- Check phone signal
- Look in spam/blocked
- Verify TWILIO_TO in .env

### "Delivery delayed"
- Normal for international SMS
- Can take 1-5 minutes
- Check message status with check_message_status.py

---

## 📚 Examples of Actual Alerts

### Real Weapon Detection
```
🚨 WEAPON ALERT!
KNIFE detected at 14:23:45
Immediate action required!
```
*Snapshot saved to: snapshots/weapon_knife_20251008_142345.jpg*

### Real Violence Detection
```
🚨 VIOLENCE DETECTED!
Fighting/assault at 15:30:22
Check camera now!
```
*Snapshot saved to: snapshots/violence_detected_20251008_153022.jpg*

### Real Fall Detection
```
⚠️ PERSON DOWN!
Fall detected at 09:15:33
Emergency response needed
```
*Snapshot saved to: snapshots/fall_detected_20251008_091533.jpg*

---

## 🎊 Message Received Success Criteria

✅ SMS arrives within 10 seconds  
✅ Message is readable and clear  
✅ Timestamp matches detection time  
✅ Action is obvious  
✅ Can quickly assess severity

---

**Last Updated:** October 8, 2025  
**Format Version:** 2.0 (Trial Account Optimized)
