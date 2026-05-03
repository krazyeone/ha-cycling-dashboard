# 🚴 HA Cycling Dashboard

> Home Assistant dashboard card for live cycling race tracking via Eurosport EPG

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.x-blue?logo=home-assistant)
![License](https://img.shields.io/badge/License-MIT-green)

Automatically pulls the Eurosport cycling EPG, translates Romanian broadcast titles to clean English race names, and displays live or upcoming races on a Home Assistant dashboard card. Updates automatically via Remote Calendar integration — no manual intervention.

---

## Features

- **Live / upcoming race display** — green for LIVE, orange for upcoming
- **Auto-translation** — Romanian broadcast names → clean English (`"Turul Ţării Bascilor"` → `"Itzulia Basque Country"`)
- **Stage number conversion** — `"Etapa a șasea"` → `"Stage 6"`
- **Encoding fix** — handles diacritics and malformed UTF-8 from EPG source
- **Graceful fallback** — shows next race when no live event is active
- **Auto-sync** — HA Remote Calendar integration polls EPG on its own schedule

---

## Architecture

```
EPG Server (ICS feed)
        ↓
HA Remote Calendar integration
        ↓
calendar.cycling_worldtour_clean (HA entity)
        ↓
custom:button-card (JavaScript translation layer)
        ↓
Dashboard card
```

---

## Quick Start

### 1. Configure credentials

```bash
cp config/.ha_config.env.example config/.ha_config.env
# Edit with your HA URL and long-lived access token
```

### 2. Add ICS Calendar integration in HA

Settings → Devices & Services → + Add Integration → **ICS Calendar**
- URL: `http://YOUR_EPG_SERVER_IP:8081/cycling_eurosport.ics`
- Name: `Cycling WorldTour Clean`

This creates entity: `calendar.cycling_worldtour_clean`

### 3. Finish setup

```bash
python3 scripts/finish_setup.py
```

Detects the calendar entity, verifies sync, and generates the final card YAML.

### 4. Add card to dashboard

Copy `cards/cycling_card_final.yaml` → HA Dashboard → Edit → Add Card → Manual YAML.

---

## Card Features

The dashboard card uses `custom:button-card` with embedded JavaScript to:
- Detect live vs. upcoming event from calendar entity state
- Translate ~20 race name mappings (Giro, Tour de France, Vuelta, Monuments, etc.)
- Convert Romanian ordinal stage numbers to English (`"a treia"` → `3`)
- Apply visual styling: gradient background, race icon, color-coded status

**Requires:** [custom:button-card](https://github.com/custom-cards/button-card) via HACS

---

## File Structure

```
ha-cycling-dashboard/
├── cards/
│   ├── cycling_card_final.yaml     ← main card (use this)
│   ├── cycling_card_working.yaml   ← stable reference
│   └── cycling_card_simple.yaml    ← minimal version
├── config/
│   └── .ha_config.env.example      ← config template
├── scripts/
│   ├── finish_setup.py             ← main setup script
│   ├── epg_eurosport_sync.py       ← EPG sync utility
│   ├── create_clean_calendar.py    ← calendar bootstrap
│   └── cycling_sync/               ← specialized sync scripts
└── archive/                        ← historical iterations
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Python 3.10+, requests |
| HA integration | WebSocket API, REST API, ICS Calendar |
| Card | custom:button-card + JavaScript |
| Data format | iCalendar (ICS), Eurosport EPG |
| Scheduling | HA Remote Calendar (automatic polling) |

---

*Eurosport EPG → Home Assistant → clean cycling card — fully automated*
