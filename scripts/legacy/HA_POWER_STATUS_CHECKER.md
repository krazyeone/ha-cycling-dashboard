# Home Assistant Power Consumption Status Checker

**Date:** 2026-03-29
**Current Status:** ⏳ **Home Assistant is restarting** (expected after automation updates)

---

## 🔌 Plugs to Monitor

### 1. Movie Center Plug
- **Sensor Entity:** `sensor.movie_center_plug_power`
- **Threshold in Automation:** > 65W (active consumption)
- **Expected Status:** Power reading in Watts

### 2. Smart Wi-Fi Plug (262)
- **Status:** 🔍 **Searching for entity** (May be under different name)
- **Possible Names:**
  - `sensor.smart_plug_262_power`
  - `sensor.sonoff_smart_plug_262_power`
  - `sensor.smart_wifi_plug_power`

---

## ⏳ When Home Assistant Comes Online

Once Home Assistant restarts (usually 2-5 minutes), you can check power consumption with:

### Option 1: Via Home Assistant Web UI
```
http://192.168.0.246:8123
→ Developer Tools → States
→ Search for "power" to find all power sensors
```

### Option 2: Via REST API (Command Line)
```bash
# Movie Center Plug
curl http://192.168.0.246:8123/api/states/sensor.movie_center_plug_power

# Smart Wi-Fi Plug (various attempts)
curl http://192.168.0.246:8123/api/states/sensor.smart_wifi_plug_262_power
curl http://192.168.0.246:8123/api/states/sensor.sonoff_smart_plug_262_power
```

### Option 3: Via SSH to Server
```bash
ssh root@192.168.0.246

# Query database
sqlite3 /homeassistant/home-assistant_v2.db \
  "SELECT entity_id, state FROM states WHERE entity_id LIKE '%power%' ORDER BY last_updated DESC LIMIT 10;"

# Or check logs
tail -f /homeassistant/home-assistant.log | grep -E "movie_center|plug.*262"
```

---

## 🔍 Finding Smart Wi-Fi Plug (262)

If you need to identify the Smart Wi-Fi Plug (262), here are the search methods:

### Check Device List
```bash
ssh root@192.168.0.246
cat /homeassistant/.storage/core.device_registry | grep -i "262\|smart.*wifi"
```

### Check Entity Registry
```bash
ssh root@192.168.0.246
cat /homeassistant/.storage/core.entity_registry | grep -i "262\|smart.*wifi" -A 10
```

### List All Power Sensors
```bash
ssh root@192.168.0.246
curl -s http://192.168.0.246:8123/api/states | grep -o '"entity_id":"sensor[^"]*power[^"]*"'
```

---

## 📊 Expected Power Readings

### Movie Center Plug (Now with Power Check ✅)
| Scenario | Power (W) | Automation Action |
|----------|-----------|------------------|
| Movie center OFF | 0-5 | No action |
| Movie center IDLE | 5-20 | No action |
| Movie center ON (active) | 65-150 | ✅ Will turn off after 30 min no presence |
| Denon amplifier running | 80-150 | ✅ Will trigger shutdown |

### Smart Wi-Fi Plug (262)
- If this is part of washing machine automation (see fixes applied):
  - **< 5W:** In standby (safe to turn off)
  - **5-50W:** Running/cycle in progress (don't turn off)
  - **> 50W:** Heavy cycle (don't turn off)

---

## ✅ Verification Checklist

Once HA is online, verify:

- [ ] Movie Center Plug power sensor reports current value
- [ ] Smart Wi-Fi Plug (262) power sensor reports current value
- [ ] Both automations are in "active" state
- [ ] No errors in /homeassistant/home-assistant.log

---

## 🚨 If HA Doesn't Come Back Online

If Home Assistant doesn't restart within 10 minutes:

```bash
# Check process
ps aux | grep homeassistant

# Check logs
tail -50 /homeassistant/home-assistant.log

# Manual restart
ssh root@192.168.0.246
supervisorctl restart homeassistant

# Or check supervisor status
supervisorctl status
```

---

## 🔙 Rollback (If Needed)

If the automation changes caused issues:

```bash
ssh root@192.168.0.246

# Restore previous version
cp /homeassistant/automations.yaml.pre_bulk_fix /homeassistant/automations.yaml

# Restart HA
supervisorctl restart homeassistant
```

---

## 📝 Next Steps

1. **Wait for Home Assistant to restart** (expected 2-5 minutes)
2. **Verify both plugs are reporting power** via UI or API
3. **Test the automations:**
   - Leave the living room for 30+ minutes
   - Check if plugs turn off as expected
   - Verify no false triggers

---

## 📚 Related Documents

- [HA_AUTOMATION_FIXES_APPLIED.md](HA_AUTOMATION_FIXES_APPLIED.md) - Details on fixes
- [HA_FIXES_EXECUTIVE_SUMMARY.md](HA_FIXES_EXECUTIVE_SUMMARY.md) - Summary
- Server Config: `/homeassistant/automations.yaml`

---

**Last Updated:** 2026-03-29 13:45 UTC
**Status:** ⏳ Home Assistant restarting...
