#!/usr/bin/env python3
"""
Home Assistant Cycling Calendar Sync - WITH REPLAY DETECTION
✅ Fixed UTF-8 encoding pentru titluri românești  
✅ Detectează și marchează reluările
✅ Live now detection și ora curentă check
✅ Improved card cu indicatori LIVE/REPLAY
"""

import requests
import json
import sys
from datetime import datetime, timedelta
import urllib3
import re
import html
from collections import defaultdict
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
    
    # Skip shows but allow exceptions
    if any(skip in title_lower for skip in ['show', 'magazin', 'știri', 'preview']):
        # Exception: keep important cycling shows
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
    current_time = now.strftime("%Y-%m-%dT%H:%M:%S")
    
    # Group by cleaned title to detect replays
    title_occurrences = defaultdict(list)
    
    for event in events:
        clean_title = event['summary']
        core_title = re.sub(r' - (Etapa|Stage) \w+', '', clean_title)  # Remove stage info for grouping
        title_occurrences[core_title].append(event)
    
    # Mark replays și live events
    for i, event in enumerate(events):
        start_dt = datetime.fromisoformat(event['start'].replace('+03:00', ''))
        end_dt = datetime.fromisoformat(event['end'].replace('+03:00', ''))
        
        # Check if LIVE NOW
        is_live = start_dt <= now <= end_dt
        
        # Check if replay (same event aired before)
        core_title = re.sub(r' - (Etapa|Stage) \w+', '', event['summary'])
        same_events = title_occurrences[core_title]
        
        # Sort by time to find first occurrence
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

def check_current_program():
    """Verifică ce rulează ACUM pe Eurosport"""
    print("📺 Checking current live program...")
    now = datetime.now()
    current_time_str = now.strftime("%Y%m%dT%H%M%S")
    
    try:
        response = requests.get(EPG_URL, timeout=10)
        response.encoding = 'utf-8'
        content = response.text
        
        current_events = []
        current_event = {}
        
        for line in content.split('\n'):
            line = line.strip()
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if current_event and 'start' in current_event and 'end' in current_event:
                    start_dt = datetime.strptime(current_event['start'], "%Y%m%dT%H%M%S")
                    end_dt = datetime.strptime(current_event['end'], "%Y%m%dT%H%M%S")
                    
                    if start_dt <= now <= end_dt and 'ciclism' in current_event.get('summary', '').lower():
                        current_events.append(current_event)
                current_event = {}
            elif line.startswith("SUMMARY:"):
                current_event['summary'] = line[8:]
            elif line.startswith("DTSTART:"):
                dt_str = line[8:]
                if len(dt_str) >= 15:
                    current_event['start'] = dt_str[:15]
            elif line.startswith("DTEND:"):
                dt_str = line[6:]
                if len(dt_str) >= 15:
                    current_event['end'] = dt_str[:15]
        
        if current_events:
            print("🔴 LIVE ACUM:")
            for event in current_events:
                clean_title = clean_event_title(event['summary'])
                start_time = datetime.strptime(event['start'], "%Y%m%dT%H%M%S").strftime("%H:%M")
                end_time = datetime.strptime(event['end'], "%Y%m%dT%H%M%S").strftime("%H:%M")
                print(f"   {start_time}-{end_time}: {clean_title}")
        else:
            print("   Nu rulează ciclism acum")
            
        return current_events
        
    except Exception as e:
        print(f"❌ Current program check failed: {e}")
        return []

def parse_ics_events():
    """Parse evenimente din EPG cu replay detection"""
    print("📡 Fetching EPG data with replay detection...")
    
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
                if event_start > now - timedelta(hours=2):  # Include recent events for live check
                    future_events.append(event)
            except:
                continue
        
        # Sort by start time
        future_events.sort(key=lambda x: x['start'])
        
        # Detect replays and live
        future_events = detect_replays_and_live(future_events)
                
        print(f"🚴 Parsed {len(events)} total, {len(future_events)} relevant events with replay detection")
        return future_events[:35]  # More events to show replays
        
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
    """Push evenimente în calendar cu status indicators"""
    print(f"📤 Pushing {len(events)} events to Home Assistant...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    success_count = 0
    live_count = 0
    replay_count = 0
    
    for i, event in enumerate(events, 1):
        try:
            if not all(key in event for key in ['summary', 'start', 'end']):
                continue
                
            # Enhanced description cu status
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
                "entity_id": CALENDAR_ENTITY,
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
                print(f"  ❌ {i:2d}. Failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Event {i} error: {e}")
            continue
    
    print(f"\n✅ Successfully pushed {success_count}/{len(events)} events")
    print(f"   🔴 Live events: {live_count}")
    print(f"   🔄 Replays: {replay_count}")
    print(f"   📺 Scheduled: {success_count - live_count - replay_count}")
    return success_count

def main():
    print("🚴 Home Assistant Cycling Calendar - WITH REPLAY DETECTION")
    print("=" * 70)
    
    # Check current program
    current_events = check_current_program()
    
    events = parse_ics_events()
    if not events:
        print("❌ No relevant events found")
        return 1
    
    print(f"\n📺 Sample events (with status):")
    for i, event in enumerate(events[:8], 1):
        status = ""
        if event.get('is_live'):
            status = "🔴 LIVE"
        elif event.get('is_replay'):
            status = "🔄 REPLAY"
        print(f"  {i}. {status} {event['summary']}")
    
    if not purge_calendar_events():
        print("⚠️  Purge failed, continuing...")
    
    success_count = push_events_to_calendar(events)
    
    print("\n" + "=" * 70)
    print(f"🏁 SYNC WITH REPLAY DETECTION COMPLETE")
    print(f"   📺 Total Events: {len(events)}")
    print(f"   ✅ Synced: {success_count}")
    
    if success_count > 0:
        next_live = next((e for e in events if e.get('is_live')), None)
        if next_live:
            print(f"   🔴 LIVE NOW: {next_live['summary']}")
        else:
            next_event = events[0]['summary']
            print(f"   ⏰ Next: {next_event}")
        
        print(f"\n🎯 Card-ul Sports acum afișează evenimente cu status LIVE/RELUARE!")
        return 0
    else:
        return 1

if __name__ == "__main__":
    exit(main())