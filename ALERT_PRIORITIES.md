# 🚨 Alert Priority System

## Overview
The Suspicious Activity Detector uses a prioritized alert system with different cooldown times based on threat level. This ensures critical threats get immediate attention while preventing SMS spam.

---

## 🔴 CRITICAL THREATS (2 Second Cooldown)
**Immediate SMS alerts via Twilio**

### 🔫 Weapon Detection
- **Cooldown:** 2 seconds
- **Alert:** Instant SMS + Email + Snapshot
- **Detected Items:** Knives, guns, baseball bats, scissors
- **Example Alert:**
  ```
  🚨 CRITICAL WEAPON ALERT: knife detected with 0.87 confidence
  Time: 2025-10-08 14:23:45
  Severity: HIGH
  Location: MacBook Camera
  ```

### 👊 Violence/Fighting Detection
- **Cooldown:** 2 seconds
- **Alert:** Instant SMS + Email + Snapshot
- **Detection Method:** AI pose analysis (raised fists, extended arms, rapid movement)
- **Example Alert:**
  ```
  🚨 SECURITY ALERT: Violence/Fighting detected
  Time: 2025-10-08 14:25:12
  Severity: HIGH
  Intensity: 0.78
  Location: MacBook Camera
  ```

---

## 🟡 HIGH PRIORITY (5 Second Cooldown)
**Fast response with moderate cooldown**

### 🤕 Fall Detection
- **Cooldown:** 5 seconds
- **Alert:** SMS + Email + Snapshot
- **Detection Method:** Body orientation analysis (person horizontal)
- **Example Alert:**
  ```
  ⚠️ SECURITY ALERT: Person fall detected - Emergency response needed
  Time: 2025-10-08 14:30:22
  Severity: HIGH
  Location: MacBook Camera
  ```

### 🚶 Loitering Detection
- **Cooldown:** 5 seconds
- **Alert:** SMS + Email + Snapshot
- **Threshold:** Person stationary for 15+ seconds
- **Example Alert:**
  ```
  ⚠️ SECURITY ALERT: Loitering detected - Duration: 18.3s
  Time: 2025-10-08 14:35:45
  Severity: MEDIUM
  Location: MacBook Camera
  ```

### 🏃 Sudden Running Detection
- **Cooldown:** 5 seconds
- **Alert:** SMS + Email + Snapshot
- **Threshold:** Movement speed > 50 pixels/frame
- **Example Alert:**
  ```
  ⚠️ SECURITY ALERT: Sudden running detected (speed: 65.4px/frame)
  Time: 2025-10-08 14:40:15
  Severity: MEDIUM
  Location: MacBook Camera
  ```

---

## 🟢 MEDIUM PRIORITY (10 Second Cooldown)
**Standard monitoring with longer cooldown**

### 🚫 Zone Intrusion
- **Cooldown:** 10 seconds
- **Alert:** SMS + Email + Snapshot
- **Detection:** Unauthorized access to restricted zones
- **Example Alert:**
  ```
  ℹ️ SECURITY ALERT: Unauthorized access to Restricted Area
  Time: 2025-10-08 14:45:30
  Severity: MEDIUM
  Location: MacBook Camera
  ```

### 👥 Overcrowding Detection
- **Cooldown:** 10 seconds
- **Alert:** SMS + Email + Snapshot
- **Threshold:** More than 4 people detected
- **Example Alert:**
  ```
  ℹ️ SECURITY ALERT: Overcrowding detected - 6 people present
  Time: 2025-10-08 14:50:20
  Severity: MEDIUM
  Location: MacBook Camera
  ```

---

## 📊 How It Works

### Alert Flow
```
1. Event Detected
   ↓
2. Check Cooldown Timer
   ↓
3. If cooldown expired:
   - Send Twilio SMS (Priority based)
   - Send Email notification
   - Save snapshot with overlay
   - Log event to CSV
   - Reset cooldown timer
   ↓
4. Continue Monitoring
```

### Cooldown Benefits
- ✅ **Prevents SMS Spam:** Won't flood your phone with duplicate alerts
- ✅ **Prioritizes Critical Threats:** Weapons & violence get 2-second cooldown
- ✅ **Saves SMS Credits:** Fewer duplicate messages = lower costs
- ✅ **Maintains Alert Quality:** Each alert is meaningful and actionable

### Example Timeline
```
14:23:45 - 🚨 Weapon detected → SMS sent
14:23:46 - 🚨 Weapon still visible → NO SMS (cooldown)
14:23:47 - 🚨 Weapon still visible → SMS sent (2 seconds passed)
14:23:48 - 🚨 Weapon still visible → NO SMS (cooldown)
14:23:49 - 🚨 Weapon still visible → SMS sent (2 seconds passed)
```

---

## 💰 SMS Cost Optimization

With the cooldown system:
- **Without cooldown:** 30 alerts/minute = 1,800 SMS/hour ≈ $116/hour 💸
- **With 2-sec cooldown:** 30 alerts/minute = 900 SMS/hour ≈ $58/hour 💰
- **With 5-sec cooldown:** 12 alerts/minute = 720 SMS/hour ≈ $46/hour 💵

**Savings:** Up to 50% reduction in SMS costs while maintaining security!

---

## ⚙️ Configuration

Edit `config.py` to adjust cooldown times:

```python
# 🚨 CRITICAL THREATS (2 second cooldown)
WEAPON_ALERT_COOLDOWN = 2        # Weapons
VIOLENCE_ALERT_COOLDOWN = 2      # Violence/Fighting

# ⚠️ HIGH PRIORITY (5 second cooldown)
FALL_ALERT_COOLDOWN = 5          # Falls
LOITERING_ALERT_COOLDOWN = 5     # Loitering
RUNNING_ALERT_COOLDOWN = 5       # Running

# ℹ️ MEDIUM PRIORITY (10 second cooldown)
INTRUSION_ALERT_COOLDOWN = 10    # Zone intrusion
OVERCROWDING_ALERT_COOLDOWN = 10 # Overcrowding
```

---

## 📱 SMS Alert Format

Each SMS alert includes:
- 🚨 **Event Type:** What was detected
- ⏰ **Timestamp:** When it happened
- 📊 **Severity:** HIGH/MEDIUM/LOW
- 📍 **Location:** Camera source
- 📝 **Details:** Additional context

**Example SMS:**
```
🚨 SECURITY ALERT 🚨

Event: weapon_knife
Time: 2025-10-08 14:23:45
Severity: HIGH
Details: CRITICAL WEAPON ALERT: knife detected with 0.87 confidence
Location: MacBook Camera
```

---

## 🎯 Best Practices

1. **Critical Events First:** Weapons & violence always get priority
2. **Reasonable Cooldowns:** Balance between responsiveness and spam prevention
3. **Test Your Setup:** Use `test_twilio.py` to verify SMS is working
4. **Monitor Costs:** Check Twilio dashboard for usage and credits
5. **Adjust as Needed:** Tune cooldown times based on your security needs

---

## 🔧 Testing

To test specific threat levels:

```bash
# Test critical threat (weapon)
# Show a knife or similar object to camera
# Expected: SMS within 2 seconds

# Test high priority (fall)
# Lie down in view of camera
# Expected: SMS within 5 seconds

# Test running detection
# Run quickly past camera
# Expected: SMS within 5 seconds
```

---

## 📞 Support

- **Issue:** Not receiving SMS alerts
  - Check `.env` file has `TWILIO_ENABLED=true`
  - Verify phone number in Twilio Console (trial accounts)
  - Run `python3 test_twilio.py` to test configuration

- **Issue:** Too many SMS alerts
  - Increase cooldown times in `config.py`
  - Adjust detection thresholds (reduce sensitivity)

- **Issue:** Missing critical alerts
  - Decrease cooldown times for critical events
  - Lower confidence thresholds in `config.py`

---

**Last Updated:** October 8, 2025  
**System:** Enhanced Suspicious Activity Detector v2.0
