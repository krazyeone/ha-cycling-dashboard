#!/usr/bin/env python3
"""
Home Assistant Cycling Calendar Sync - IMPROVED VERSION
✅ Fixed UTF-8 encoding pentru titluri românești
✅ Îmbunătățit parsing și filtrare evenimente
✅ Card template pentru dashboard
"""

import requests
import json
import sys
from datetime import datetime, timedelta
import urllib3
import re
import html
urllib3.disable_warnings()

# ── Configuration ────────────────────────────────────────────────────────────
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

CALENDAR_ENTITY = "calendar.ciclism_pro_worldtour"

def fix_romanian_encoding(text):
    """Fix caractere românești mal-encodate"""
    if not text:
        return text
        
    # Mapping pentru caractere românești mal-encodate
    replacements = {
        'Ã¢': 'â',  # â
        'Ä': 'ă',   # ă 
        'Ã®': 'î',  # î
        'È': 'ș',   # ș
        'Ț': 'ț',   # ț (dacă pare corect dar nu e)
        'Å¢': 'Ț',  # Ț
        'È™': 'ș',  # ș
        'È›': 'ț',  # ț
        'Äƒ': 'ă',  # ă
    }
    
    # Aplică replacement-urile
    for bad, good in replacements.items():
        text = text.replace(bad, good)
    
    # Clean HTML entities if any
    text = html.unescape(text)
    
    return text

def clean_event_title(title):
    """Curăță și îmbunătățește titlul evenimentului"""
    if not title:
        return title
    
    # Fix encoding
    title = fix_romanian_encoding(title)
    
    # Remove redundant channel info și clean up
    title = re.sub(r'^\[Eurosport [12] HD\]\s*', '', title)
    
    # Clean 'Ciclism:' redundant prefix
    if title.startswith('Ciclism:'):
        title = title[8:].strip()
    
    # Improve common race names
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
    
    # Capitalize first letter și clean spaces
    title = re.sub(r'\s+', ' ', title.strip())
    if title:
        title = title[0].upper() + title[1:]
    
    return title

def is_relevant_cycling_event(title):
    """Filtrează doar evenimentele relevante de ciclism"""
    title_lower = title.lower()
    
    # Skip generic shows
    if any(skip in title_lower for skip in ['show', 'magazin', 'știri', 'preview']):
        return False
    
    # Keep important races și stages
    important_keywords = [
        'tour', 'giro', 'vuelta', 'itzulia', 'clasica', 'clásica',
        'etapa', 'stage', 'prologue', 'prolog', 'world tour',
        'monument', 'ronde', 'flanders', 'roubaix', 'liège',
        'lombardia', 'milan', 'sanremo'
    ]
    
    return any(keyword in title_lower for keyword in important_keywords)

def parse_ics_events():
    """Parse evenimente din EPG cu encoding fix și filtrare"""
    print("📡 Fetching EPG data with encoding fix...")
    try:
        # Request with proper encoding
        response = requests.get(EPG_URL, timeout=10)
        response.encoding = 'utf-8'  # Force UTF-8
        content = response.text
        
        events = []
        unique_events = {}
        current_event = {}
        
        for line in content.split('\n'):
            line = line.strip()
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if current_event and 'start' in current_event and 'summary' in current_event:
                    # Clean și verifică relevance
                    raw_title = current_event['summary']
                    clean_title = clean_event_title(raw_title)
                    
                    if is_relevant_cycling_event(clean_title):
                        current_event['summary'] = clean_title
                        current_event['channel'] = 'Eurosport 1' if 'Eurosport 1' in raw_title else 'Eurosport 2'
                        
                        # De-duplicare
                        key = (current_event['start'], clean_title)
                        if key not in unique_events:
                            unique_events[key] = current_event
                            events.append(current_event)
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
        
        # Filter future events și sort by date
        now = datetime.now()
        future_events = []
        for event in events:
            try:
                event_start = datetime.fromisoformat(event['start'].replace('+03:00', ''))
                if event_start > now:
                    future_events.append(event)
            except:
                continue
        
        # Sort by start time
        future_events.sort(key=lambda x: x['start'])
                
        print(f"🚴 Parsed {len(events)} total, {len(future_events)} relevant future events")
        return future_events[:30]  # Limitează la 30 evenimente relevante
        
    except Exception as e:
        print(f"❌ EPG parsing failed: {e}")
        return []

def purge_calendar_events():
    """Șterge evenimente existente"""
    print("🧹 Purging existing calendar events...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    now = datetime.now()
    start_date = now.strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=21)).strftime("%Y-%m-%d")
    
    try:
        url = f"{HA_URL}/api/calendars/{CALENDAR_ENTITY}?start={start_date}&end={end_date}"
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        
        if response.status_code == 200:
            existing_events = response.json()
            print(f"📅 Found {len(existing_events)} events to purge")
            
            deleted_count = 0
            for event in existing_events:
                if 'uid' in event:
                    delete_payload = {
                        "entity_id": CALENDAR_ENTITY,
                        "uid": event['uid']
                    }
                    
                    delete_response = requests.post(
                        f"{HA_URL}/api/services/calendar/delete_event",
                        headers=headers,
                        json=delete_payload,
                        verify=False,
                        timeout=5
                    )
                    if delete_response.status_code == 200:
                        deleted_count += 1
                        
            print(f"🗑️  Deleted {deleted_count} events")
            return True
        else:
            print(f"⚠️  Cannot fetch existing events: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Purge failed: {e}")
        return False

def push_events_to_calendar(events):
    """Push evenimente în calendar cu encoding corect"""
    print(f"📤 Pushing {len(events)} events to Home Assistant...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    success_count = 0
    
    for i, event in enumerate(events, 1):
        try:
            if not all(key in event for key in ['summary', 'start', 'end']):
                continue
                
            # Create description cu canal
            description = f"{event.get('channel', 'Eurosport')} • {event.get('description', 'Live cycling coverage')}"
            
            payload = {
                "entity_id": CALENDAR_ENTITY,
                "summary": event['summary'][:80],  # HA title limit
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
                print(f"  ✅ {i:2d}. {event['summary']}")
            else:
                print(f"  ❌ {i:2d}. Failed: {response.status_code} - {event['summary'][:50]}...")
                
        except Exception as e:
            print(f"❌ Event {i} error: {e}")
            continue
    
    print(f"\n✅ Successfully pushed {success_count}/{len(events)} events")
    return success_count

def generate_dashboard_card():
    """Generează template pentru card HA dashboard"""
    card_template = '''
# Home Assistant Dashboard Card Template - Cycling Pro
# Copy-paste in Dashboard → Edit → Add Card → Manual

type: vertical-stack
cards:
  - type: custom:button-card
    entity: calendar.ciclism_pro_worldtour
    name: "🚴 Cycling Pro - WorldTour"
    show_state: false
    styles:
      card:
        - background: "linear-gradient(135deg, #2c5aa0 0%, #1e3a5f 100%)"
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
      - calendar.ciclism_pro_worldtour
    initial_view: listWeek
    
  - type: conditional
    conditions:
      - entity: calendar.ciclism_pro_worldtour
        state: "on"
    card:
      type: custom:button-card
      entity: calendar.ciclism_pro_worldtour
      name: "🔴 LIVE ACUM"
      show_state: false
      styles:
        card:
          - background: "#dc3545"
          - color: white
          - animation: "blink 1s ease-in-out infinite alternate"
        name:
          - font-weight: bold
'''
    
    print("\n📱 DASHBOARD CARD TEMPLATE:")
    print("=" * 50)
    print(card_template)
    print("=" * 50)
    print("📋 Copy-paste în Home Assistant Dashboard → Edit → Add Card → Manual")

def main():
    print("🚴 Home Assistant Cycling Calendar - IMPROVED SYNC")
    print("=" * 60)
    
    events = parse_ics_events()
    if not events:
        print("❌ No relevant events found")
        return 1
    
    print(f"\n📺 Sample event titles (after cleanup):")
    for i, event in enumerate(events[:5], 1):
        print(f"  {i}. {event['summary']}")
    
    if not purge_calendar_events():
        print("⚠️  Purge failed, continuing...")
    
    success_count = push_events_to_calendar(events)
    
    print("\n" + "=" * 60)
    print(f"🏁 IMPROVED SYNC COMPLETE")
    print(f"   📺 Relevant Events: {len(events)}")
    print(f"   ✅ Synced: {success_count}")
    
    if success_count > 0:
        next_event = events[0]['summary']
        print(f"   ⏰ Next: {next_event}")
        generate_dashboard_card()
        
        print(f"\n🎯 Card-ul Sports acum afișează {success_count} evenimente cu titluri românești corecte!")
        return 0
    else:
        return 1

if __name__ == "__main__":
    exit(main())