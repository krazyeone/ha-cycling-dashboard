# Home Assistant Cycling Card - Implementation & Testing Guide

## Quick Summary

The working cycling card is ready in: `/home/george/HomeAssistant_Project/cards/cycling_card_working.yaml`

This card:
✅ Displays current live race (if active) or next upcoming race
✅ Translates Romanian race names to English (Itzulia Basque Country, Paris-Roubaix, etc.)
✅ Converts Romanian stage numbers to English (Etapa a șasea → Stage 6)
✅ Shows correct timing (date + 24-hour time format)
✅ Uses green color for LIVE events, orange for upcoming
✅ Handles missing data gracefully
✅ Professional styling with gradients and icons

## Installation Steps

### 1. Verify EPG Server is Running

```bash
curl http://localhost:8081/cycling_eurosport.ics | head -20
```

Should show recent cycling events with summaries like:
- "Ciclism: Turul Ţării Bascilor - Etapa a șasea"
- "Ciclism: Paris Roubaix - Feminin"

### 2. Create Calendar in Home Assistant

Manual UI setup:
1. Settings → Devices & Services → + Create Integration
2. Search for "ICS Calendar" 
3. Add integration with:
   - **URL**: `http://192.168.0.146:8081/cycling_eurosport.ics`
   - **Name**: `Cycling WorldTour Clean`

This creates entity: `calendar.cycling_worldtour_clean`

### 3. Install custom:button-card (Required)

In Home Assistant:
1. HACS → Frontend → Search "button-card"
2. Click "Button Card" → Install
3. Restart Home Assistant

### 4. Add the Card to Dashboard

Home Assistant UI:
1. Dashboard → Edit → Create new card
2. Code editor → Paste entire content from: `cycling_card_working.yaml`
3. Save

OR edit via YAML:
```bash
cat /home/george/HomeAssistant_Project/cards/cycling_card_working.yaml
# Copy all content, paste into HA dashboard card editor
```

## Testing & Verification

### Test 1: Verify Calendar Entity Exists

Home Assistant → Developer Tools → States
Search for: `calendar.cycling_worldtour_clean`

Expected attributes:
- `state`: `off` (currently not active) or `on` (during event)
- `summary`: "Ciclism: Turul Ţării Bascilor - Etapa a șasea"
- `start_time`: "2026-04-13T01:00:00+00:00"
- `end_time`: "2026-04-13T02:30:00+00:00"
- `description`: "Canal: Eurosport 1 HD"

### Test 2: Verify Card Displays

After adding card to dashboard:
- Should show "🚴 NEXT RACE" (orange background, bike icon)
- Should display translated race name (e.g., "Itzulia Basque Country - Stage 6")
- Should show date and time (e.g., "Today · 14:00 – 15:30")

### Test 3: Translation Verification

Input from ICS:
```
Ciclism: Turul Ţării Bascilor - Etapa a șasea
```

Expected card display:
```
Itzulia Basque Country - Stage 6
```

Other translations tested:
- "Paris Roubaix" → "Paris-Roubaix"
- "Feminin" → "(Women)"
- "Etapa a cincea" → "Stage 5"
- "Etapa a patra" → "Stage 4"

### Test 4: Timing Accuracy

Check that times are correct:
- Dates show as "Today", "Tomorrow", or "Mon 13 Apr"
- Times in 24-hour format: "14:00", "09:30", etc.
- End times included when available

## Troubleshooting

### Card shows "No race scheduled"

1. Check EPG server: `curl http://localhost:8081/cycling_eurosport.ics`
2. Verify calendar entity exists in HA States
3. Check calendar synced recently (HA → Devices → ICS Calendar)
4. Reload calendar: Settings → Devices & Services → ICS Calendar → Options → Reload

### Card shows Romanian text

1. JavaScript may not be executing
2. Ensure custom:button-card is installed
3. Check browser console for errors (F12 → Console)
4. Try refreshing dashboard (Ctrl+Shift+R)

### Times showing incorrectly

1. Verify timezone in HA: Settings → System → General
2. Check that start_time/end_time attributes exist in States
3. ICS times are UTC (Z format), HA converts to local timezone automatically

### Card layout broken

1. Try full page refresh: Ctrl+Shift+R (clear cache)
2. Check custom:button-card version (HACS → Frontend → Button Card)
3. Verify no conflicting card configurations

## File Locations

| File | Purpose |
|------|---------|
| `/home/george/HomeAssistant_Project/cards/cycling_card_working.yaml` | **MAIN WORKING CARD** - Copy-paste into HA |
| `/home/george/HomeAssistant_Project/cards/cycling_card_simple.yaml` | Alternative simpler version |
| `/home/george/HomeAssistant_Project/www/eurosport_ciclism.ics` | Sample ICS data |
| `http://localhost:8081/cycling_eurosport.ics` | Live EPG server |

## Daily Sync

The EPG calendar syncs automatically:
1. **Remote Calendar integration** fetches from EPG server hourly
2. **Home Assistant** caches the result
3. **Card** displays latest event data

Force refresh if needed:
- HA → Settings → Devices & Services → ICS Calendar → Options → Reload

## JavaScript Transformations

The card performs these transformations via JavaScript:

```javascript
// 1. Remove prefix
"Ciclism: Turul Ţării Bascilor - Etapa a șasea"
→ "Turul Ţării Bascilor - Etapa a șasea"

// 2. Translate race names
"Turul Ţării Bascilor" → "Itzulia Basque Country"

// 3. Translate stage numbers
"Etapa a șasea" → "Stage 6"

// 4. Clean channel info
"[Eurosport 1 HD]" → removed

// 5. Translate feminine variant
"- Feminin" → "(Women)"

// 6. Format timing
"2026-04-13T01:00:00Z" → "Today · 01:00"
```

## Custom Styling

Adjust colors/appearance by editing these sections in the YAML:

```yaml
color: |
  [[[
    return entity.state === 'on' 
      ? 'rgb(76, 175, 80)'      // Green for LIVE
      : 'rgb(255, 152, 0)';      // Orange for upcoming
  ]]]
```

Change RGB values for different colors:
- Red: `rgb(244, 67, 54)`
- Blue: `rgb(33, 150, 243)`
- Purple: `rgb(156, 39, 176)`
- etc.

## Questions & Support

1. **Calendar not showing**: Verify ICS URL in HA integration
2. **Wrong translations**: Add more entries to the translation maps in JavaScript
3. **Timing issues**: Check Home Assistant timezone settings
4. **Card errors**: Check browser console (F12) for JavaScript errors
