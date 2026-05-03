#!/usr/bin/env python3
"""
Home Assistant Cycling Calendar Sync - COMPLETE SYNC
Push direct în calendar.ciclism_pro_worldtour

BULLETPROOF: Purge + Push pentru sincronizare completă
"""

import requests
import json
import sys
from datetime import datetime, timedelta
import urllib3
from uuid import uuid4
urllib3.disable_warnings()

# ── Configuration ────────────────────────────────────────────────────────────
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

CALENDAR_ENTITY = "calendar.ciclism_pro_worldtour"

def parse_ics_events():
    """Parse evenimente din EPG cu de-duplicare"""
    print("📡 Fetching EPG data...")
    try:
        response = requests.get(EPG_URL, timeout=10)
        content = response.text
        
        events = []
        unique_events = {}  # De-duplicare: key = (start_time, summary)
        current_event = {}
        
        for line in content.split('\n'):
            line = line.strip()
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if current_event and 'start' in current_event and 'summary' in current_event:
                    # De-duplicare
                    key = (current_event['start'], current_event['summary'])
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
                        # Romanian timezone +03:00 (EET/EEST)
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
                current_event['description'] = line[12:]
        
        # Filtrează doar evenimente viitoare
        now = datetime.now()
        future_events = []
        for event in events:
            try:
                event_start = datetime.fromisoformat(event['start'].replace('+03:00', ''))
                if event_start > now:
                    future_events.append(event)
            except:
                continue
                
        print(f"🚴 Parsed {len(events)} total, {len(future_events)} future cycling events")
        return future_events[:50]  # Limitează la 50 evenimente pentru HA
        
    except Exception as e:
        print(f"❌ EPG parsing failed: {e}")
        return []

def purge_calendar_events():
    """Șterge toate evenimentele existente din calendar"""
    print("🧹 Purging existing calendar events...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    
    # Get perioada pentru purge (următoarele 30 zile)
    now = datetime.now()
    start_date = now.strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=30)).strftime("%Y-%m-%d")
    
    try:
        # Get evenimente existente
        url = f"{HA_URL}/api/calendars/{CALENDAR_ENTITY}?start={start_date}&end={end_date}"
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        
        if response.status_code == 200:
            existing_events = response.json()
            print(f"📅 Found {len(existing_events)} events to purge")
            
            # Delete fiecare eveniment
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
    """Push evenimente în calendar HA"""
    print(f"📤 Pushing {len(events)} events to Home Assistant...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    success_count = 0
    
    for i, event in enumerate(events, 1):
        try:
            # Verifică că avem datele necesare
            if not all(key in event for key in ['summary', 'start', 'end']):
                print(f"⚠️  Event {i}: Missing required fields")
                continue
                
            # Create event payload
            payload = {
                "entity_id": CALENDAR_ENTITY,
                "summary": event['summary'][:100],  # Limitează lungimea
                "description": event.get('description', '')[:200],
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
                if i % 10 == 0:  # Progress every 10 events
                    print(f"  📊 Progress: {i}/{len(events)} events pushed")
            else:
                print(f"❌ Event {i} failed: {response.status_code} - {event['summary'][:50]}...")
                
        except Exception as e:
            print(f"❌ Event {i} error: {e}")
            continue
    
    print(f"✅ Successfully pushed {success_count}/{len(events)} events")
    return success_count

def main():
    print("🚴 Home Assistant Cycling Calendar - COMPLETE SYNC")
    print("=" * 55)
    
    # Step 1: Parse EPG events
    events = parse_ics_events()
    if not events:
        print("❌ No events found, aborting sync")
        return 1
    
    # Step 2: Purge existing events
    if not purge_calendar_events():
        print("⚠️  Purge failed, but continuing with push...")
    
    # Step 3: Push new events
    success_count = push_events_to_calendar(events)
    
    # Final summary
    print("\n" + "=" * 55)
    print(f"🏁 SYNC COMPLETE")
    print(f"   📺 EPG Events: {len(events)}")
    print(f"   ✅ Synced: {success_count}")
    print(f"   ⏰ Next event: {events[0]['summary'] if events else 'None'}")
    
    if success_count > 0:
        print(f"\n🎯 Cardul Sports din HA dashboard ar trebui să afișeze acum {success_count} evenimente!")
        return 0
    else:
        print(f"\n❌ Sync failed - check HA logs")
        return 1

if __name__ == "__main__":
    exit(main())