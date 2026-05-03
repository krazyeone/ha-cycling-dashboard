#!/usr/bin/env python3
"""
Home Assistant Cycling Calendar - CREATE FRESH CALENDAR
Creează un calendar nou curat în loc să curețe cel vechi
"""

import requests
import json
from datetime import datetime, timedelta
import urllib3
import re
import html
from collections import defaultdict
urllib3.disable_warnings()

# Configuration
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

# NEW CALENDAR NAME - clean start
NEW_CALENDAR_ENTITY = "calendar.cycling_worldtour_clean"

def fix_romanian_encoding(text):
    """Fix caractere românești mal-encodate"""
    if not text:
        return text
        
    replacements = {
        'Ã¢': 'â', 'Ä': 'ă', 'Ã®': 'î', 'È': 'ș', 'Ț': 'ț',
        'Å¢': 'Ț', 'È™': 'ș', 'È›': 'ț', 'Äƒ': 'ă', 'Ţ': 'Ț'
    }
    
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    
    return html.unescape(text)

def clean_event_title(title):
    """Curăță și îmbunătățește titlul evenimentului"""
    if not title:
        return title
    
    title = fix_romanian_encoding(title)
    title = re.sub(r'^\[Eurosport [12] HD\]\s*', '', title)
    
    if title.startswith('Ciclism:'):
        title = title[8:].strip()
    
    # Improve race names
    title_replacements = {
        'Turul Ţării Bascilor': 'Itzulia Basque Country',
        'Turul Țării Bascilor': 'Itzulia Basque Country', 
        'Show-ul de ciclism': 'Cycling Show',
        'Turul Franţei': 'Tour de France',
        'Turul Franței': 'Tour de France',
        'Turul Italiei': 'Giro d\'Italia',
        'Turul Spaniei': 'Vuelta a España',
        'Clasica': 'Clásica',
    }
    
    for old, new in title_replacements.items():
        title = title.replace(old, new)
    
    title = re.sub(r'\s+', ' ', title.strip())
    if title:
        title = title[0].upper() + title[1:]
    
    return title

def is_relevant_cycling_event(title):
    """Filtrează doar evenimentele relevante de ciclism"""
    title_lower = title.lower()
    
    if any(skip in title_lower for skip in ['show', 'magazin', 'știri', 'preview']):
        if not any(keep in title_lower for keep in ['cycling show', 'ciclism show']):
            return False
    
    important_keywords = [
        'tour', 'giro', 'vuelta', 'itzulia', 'clasica', 'clásica',
        'etapa', 'stage', 'prologue', 'prolog', 'world tour',
        'monument', 'ronde', 'flanders', 'roubaix', 'liège',
        'lombardia', 'milan', 'sanremo', 'cycling show'
    ]
    
    return any(keyword in title_lower for keyword in important_keywords)

def detect_replays_and_live(events):
    """Detectează reluări și evenimente live"""
    now = datetime.now()
    
    # Group by cleaned title to detect replays
    title_occurrences = defaultdict(list)
    
    for event in events:
        clean_title = event['summary']
        core_title = re.sub(r' - (Etapa|Stage) \w+', '', clean_title)
        title_occurrences[core_title].append(event)
    
    # Mark replays și live events
    for event in events:
        start_dt = datetime.fromisoformat(event['start'].replace('+03:00', ''))
        end_dt = datetime.fromisoformat(event['end'].replace('+03:00', ''))
        
        # Check if LIVE NOW
        is_live = start_dt <= now <= end_dt
        
        # Check if replay
        core_title = re.sub(r' - (Etapa|Stage) \w+', '', event['summary'])
        same_events = title_occurrences[core_title]
        same_events_sorted = sorted(same_events, key=lambda x: x['start'])
        is_replay = len(same_events_sorted) > 1 and event != same_events_sorted[0]
        
        # Update title with status
        original_title = event['summary']
        
        if is_live:
            event['summary'] = f"🔴 LIVE: {original_title}"
            event['is_live'] = True
        elif is_replay:
            event['summary'] = f"🔄 RELUARE: {original_title}"
            event['is_replay'] = True
        else:
            event['is_live'] = False
            event['is_replay'] = False
    
    return events

def parse_ics_events():
    """Parse evenimente din EPG cu replay detection"""
    print("📡 Fetching clean EPG data...")
    
    try:
        response = requests.get(EPG_URL, timeout=10)
        response.encoding = 'utf-8'
        content = response.text
        
        events = []
        current_event = {}
        
        for line in content.split('\n'):
            line = line.strip()
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if current_event and 'start' in current_event and 'summary' in current_event:
                    raw_title = current_event['summary']
                    clean_title = clean_event_title(raw_title)
                    
                    if is_relevant_cycling_event(clean_title):
                        current_event['summary'] = clean_title
                        current_event['channel'] = 'Eurosport 1' if 'Eurosport 1' in raw_title else 'Eurosport 2'
                        events.append(current_event.copy())
                current_event = {}
            elif line.startswith("SUMMARY:"):
                current_event['summary'] = line[8:]
            elif line.startswith("DTSTART:"):
                dt_str = line[8:]
                if 'T' in dt_str and len(dt_str) >= 15:
                    try:
                        dt = datetime.strptime(dt_str[:15], "%Y%m%dT%H%M%S")
                        current_event['start'] = dt.strftime("%Y-%m-%dT%H:%M:%S+03:00")
                    except ValueError:
                        continue
            elif line.startswith("DTEND:"):
                dt_str = line[6:]
                if 'T' in dt_str and len(dt_str) >= 15:
                    try:
                        dt = datetime.strptime(dt_str[:15], "%Y%m%dT%H%M%S")
                        current_event['end'] = dt.strftime("%Y-%m-%dT%H:%M:%S+03:00")
                    except ValueError:
                        continue
            elif line.startswith("DESCRIPTION:"):
                current_event['description'] = fix_romanian_encoding(line[12:])
        
        # Filter future events
        now = datetime.now()
        future_events = []
        for event in events:
            try:
                event_start = datetime.fromisoformat(event['start'].replace('+03:00', ''))
                if event_start > now - timedelta(hours=2):
                    future_events.append(event)
            except:
                continue
        
        future_events.sort(key=lambda x: x['start'])
        future_events = detect_replays_and_live(future_events)
                
        print(f"🚴 Parsed {len(events)} total, {len(future_events)} clean future events")
        return future_events[:25]  # Limit for clean start
        
    except Exception as e:
        print(f"❌ EPG parsing failed: {e}")
        return []

def create_fresh_calendar(events):
    """Creează evenimente în noul calendar curat"""
    print(f"📤 Creating fresh calendar with {len(events)} clean events...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    success_count = 0
    live_count = 0
    replay_count = 0
    
    for i, event in enumerate(events, 1):
        try:
            if not all(key in event for key in ['summary', 'start', 'end']):
                continue
                
            # Enhanced description
            description = f"{event.get('channel', 'Eurosport')} • "
            if event.get('is_live'):
                description += "🔴 TRANSMISIE LIVE"
                live_count += 1
            elif event.get('is_replay'):
                description += "🔄 RELUARE"
                replay_count += 1
            else:
                description += "📺 Transmisie programată"
            
            payload = {
                "entity_id": NEW_CALENDAR_ENTITY,
                "summary": event['summary'][:80],
                "description": description[:150],
                "start_date_time": event['start'],
                "end_date_time": event['end']
            }
            
            response = requests.post(
                f"{HA_URL}/api/services/calendar/create_event",
                headers=headers,
                json=payload,
                verify=False,
                timeout=10
            )
            
            if response.status_code == 200:
                success_count += 1
                status_icon = "🔴" if event.get('is_live') else "🔄" if event.get('is_replay') else "📺"
                print(f"  ✅ {i:2d}. {status_icon} {event['summary']}")
            else:
                print(f"  ❌ {i:2d}. Failed: {response.status_code} - {event['summary'][:50]}...")
                
        except Exception as e:
            print(f"❌ Event {i} error: {e}")
            continue
    
    print(f"\n✅ Fresh calendar created: {success_count}/{len(events)} events")
    print(f"   🔴 Live: {live_count}")
    print(f"   🔄 Replays: {replay_count}")
    print(f"   📺 Scheduled: {success_count - live_count - replay_count}")
    return success_count

def generate_fresh_card_config():
    """Generează config pentru noul card curat"""
    card_template = f'''
# HOME ASSISTANT FRESH CYCLING CARD CONFIG
# Copy-paste în Dashboard → Edit → Add Card → Manual
# Calendar entity: {NEW_CALENDAR_ENTITY}

type: vertical-stack
cards:
  - type: custom:button-card
    entity: {NEW_CALENDAR_ENTITY}
    name: "🚴 Cycling WorldTour (Clean)"
    show_state: false
    styles:
      card:
        - background: "linear-gradient(135deg, #28a745 0%, #20c997 100%)"
        - border-radius: 12px
        - padding: 8px
      name:
        - color: white
        - font-weight: bold
        - font-size: 16px
    tap_action:
      action: more-info

  - type: calendar
    entities:
      - {NEW_CALENDAR_ENTITY}
    initial_view: listWeek
    
  - type: conditional
    conditions:
      - entity: {NEW_CALENDAR_ENTITY}
        state: "on"
    card:
      type: custom:button-card
      entity: {NEW_CALENDAR_ENTITY}
      name: "🔴 LIVE ACUM"
      show_state: false
      styles:
        card:
          - background: "#dc3545"
          - color: white
          - animation: "blink 1s ease-in-out infinite alternate"
        name:
          - font-weight: bold
          
# ── IMPORTANT: Update entity name ──
# Old: calendar.ciclism_pro_worldtour  
# New: {NEW_CALENDAR_ENTITY}
'''
    
    print("\n📱 FRESH CARD CONFIG:")
    print("=" * 60)
    print(card_template)
    print("=" * 60)

def main():
    print("🆕 HOME ASSISTANT CYCLING - FRESH CALENDAR")
    print("=" * 65)
    print(f"🎯 Creating new calendar: {NEW_CALENDAR_ENTITY}")
    print("   This bypasses the old corrupted calendar")
    print("=" * 65)
    
    events = parse_ics_events()
    if not events:
        print("❌ No events found")
        return 1
    
    print(f"\n📺 Sample clean events:")
    for i, event in enumerate(events[:5], 1):
        status = ""
        if event.get('is_live'):
            status = "🔴 LIVE"
        elif event.get('is_replay'):
            status = "🔄 REPLAY"
        print(f"  {i}. {status} {event['summary']}")
    
    success_count = create_fresh_calendar(events)
    
    print("\n" + "=" * 65)
    print(f"🏁 FRESH CALENDAR CREATED")
    print(f"   📺 Events: {len(events)}")
    print(f"   ✅ Created: {success_count}")
    print(f"   📅 Calendar: {NEW_CALENDAR_ENTITY}")
    
    if success_count > 0:
        generate_fresh_card_config()
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"1. Go to Home Assistant Dashboard")
        print(f"2. Edit your Sports card")
        print(f"3. Replace calendar entity: calendar.ciclism_pro_worldtour")
        print(f"4. With new entity: {NEW_CALENDAR_ENTITY}")
        print(f"5. Or use the fresh card config above")
        print(f"\n✅ New calendar has CLEAN encoding - no more Å¢Ärii!")
        return 0
    else:
        return 1

if __name__ == "__main__":
    exit(main())