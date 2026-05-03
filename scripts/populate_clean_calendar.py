#!/usr/bin/env python3
"""
Populează calendarul nou creat cu evenimente curate
RUN DUPĂ ce ai creat calendarul manual în HA
"""

import requests
import json
from datetime import datetime, timedelta
import urllib3
import re
import html
urllib3.disable_warnings()

# Configuration
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

# După crearea manuală, entitatea va fi:
CALENDAR_ENTITY = "calendar.cycling_worldtour_clean"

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

def get_clean_events():
    """Parse evenimente din EPG cu encoding perfect"""
    print("📡 Fetching EPG data...")
    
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
                
        print(f"🚴 Found {len(events)} total, {len(future_events)} relevant events")
        return future_events[:15]  # Doar primele 15 pentru test
        
    except Exception as e:
        print(f"❌ EPG parsing failed: {e}")
        return []

def populate_calendar(events):
    """Populează calendarul cu evenimente curate"""
    print(f"📅 Populating calendar with {len(events)} clean events...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    success_count = 0
    
    for i, event in enumerate(events, 1):
        try:
            payload = {
                "entity_id": CALENDAR_ENTITY,
                "summary": event['summary'][:75],
                "description": f"🚴 {event.get('channel', 'Eurosport')} • WorldTour",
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
                print(f"  ❌ {i:2d}. Failed {response.status_code}: {event['summary']}")
                
        except Exception as e:
            print(f"❌ Event {i} error: {e}")
            continue
    
    print(f"\n✅ Successfully added {success_count}/{len(events)} events")
    return success_count

def check_calendar_exists():
    """Verifică dacă calendarul a fost creat"""
    try:
        response = requests.get(f"{HA_URL}/api/states/{CALENDAR_ENTITY}", 
                              headers={"Authorization": f"Bearer {HA_TOKEN}"}, 
                              verify=False, timeout=5)
        
        if response.status_code == 200:
            print(f"✅ Calendar found: {CALENDAR_ENTITY}")
            return True
        else:
            print(f"❌ Calendar not found: {CALENDAR_ENTITY}")
            print("   Please create it manually in HA first!")
            return False
    except Exception as e:
        print(f"❌ Error checking calendar: {e}")
        return False

def main():
    print("📅 POPULATE CLEAN CALENDAR")
    print("=" * 40)
    
    # Check dacă calendarul există
    if not check_calendar_exists():
        print("\n📱 CREATE CALENDAR FIRST:")
        print("1. Settings → Devices & Services")
        print("2. + Add Integration → Local Calendar")
        print("3. Name: 'Cycling WorldTour Clean'")
        print("4. Submit")
        print("5. Run this script again")
        return 1
    
    events = get_clean_events()
    if not events:
        print("❌ No events found")
        return 1
    
    success_count = populate_calendar(events)
    
    print("\n" + "=" * 40)
    print(f"🏁 CALENDAR POPULATED")
    print(f"   📅 Entity: {CALENDAR_ENTITY}")
    print(f"   ✅ Events: {success_count}")
    print(f"\n🎯 Update your card entity to: {CALENDAR_ENTITY}")
    
    return 0

if __name__ == "__main__":
    exit(main())