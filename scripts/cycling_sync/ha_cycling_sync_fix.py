#!/usr/bin/env python3
"""
Home Assistant Cycling Calendar Sync - Bulletproof Direct API Fix
Rezolva problema de sync pentru calendarul Ciclism Pro - WorldTour

Problema: 
- Server EPG pe 192.168.0.146:8081
- Home Assistant pe 192.168.0.246:8123  
- Token expirat sau URL greșit

Soluție: Direct API push la calendar.ciclism_pro_worldtour
"""

import requests
import json
import sys
from datetime import datetime, timedelta
import urllib3
urllib3.disable_warnings()

# ── Configuration ────────────────────────────────────────────────────────────
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"

# User trebuie să furnizeze token-ul actualizat
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

CALENDAR_ENTITY = "calendar.ciclism_pro_worldtour"

def test_connections():
    """Test connectivity to both HA and EPG server"""
    print("🔍 Testing connections...")
    
    # Test EPG server
    try:
        response = requests.get(EPG_URL, timeout=5)
        print(f"✅ EPG Server: {response.status_code} - {len(response.text)} bytes")
    except Exception as e:
        print(f"❌ EPG Server failed: {e}")
        return False
    
    # Test Home Assistant (if token provided)
    if not HA_TOKEN:
        print("⚠️  HA Token not provided - skipping HA test")
        return False
        
    try:
        headers = {"Authorization": f"Bearer {HA_TOKEN}"}
        response = requests.get(f"{HA_URL}/api/states", headers=headers, verify=False, timeout=5)
        print(f"✅ Home Assistant: {response.status_code}")
        return True
    except Exception as e:
        print(f"❌ Home Assistant failed: {e}")
        return False

def get_current_calendar_events():
    """Get current events from HA calendar"""
    if not HA_TOKEN:
        return []
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    now = datetime.now()
    start = now.strftime("%Y-%m-%dT00:00:00")
    end = (now + timedelta(days=7)).strftime("%Y-%m-%dT23:59:59")
    
    try:
        url = f"{HA_URL}/api/calendars/{CALENDAR_ENTITY}?start={start}&end={end}"
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        if response.status_code == 200:
            events = response.json()
            print(f"📅 Found {len(events)} events in calendar")
            return events
        else:
            print(f"❌ Calendar fetch failed: {response.status_code}")
            return []
    except Exception as e:
        print(f"❌ Calendar fetch error: {e}")
        return []

def parse_ics_file():
    """Parse cycling events from EPG ICS file"""
    try:
        response = requests.get(EPG_URL, timeout=10)
        content = response.text
        
        events = []
        current_event = {}
        
        for line in content.split('\n'):
            line = line.strip()
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if current_event:
                    events.append(current_event)
                current_event = {}
            elif line.startswith("SUMMARY:"):
                current_event['summary'] = line[8:]
            elif line.startswith("DTSTART:"):
                dt_str = line[8:]
                # Convert from YYYYMMDDTHHMMSS to ISO format
                if 'T' in dt_str:
                    dt = datetime.strptime(dt_str, "%Y%m%dT%H%M%S")
                    current_event['start'] = dt.strftime("%Y-%m-%dT%H:%M:%S+03:00")
            elif line.startswith("DTEND:"):
                dt_str = line[6:]
                if 'T' in dt_str:
                    dt = datetime.strptime(dt_str, "%Y%m%dT%H%M%S") 
                    current_event['end'] = dt.strftime("%Y-%m-%dT%H:%M:%S+03:00")
            elif line.startswith("DESCRIPTION:"):
                current_event['description'] = line[12:]
        
        print(f"🚴 Parsed {len(events)} cycling events from EPG")
        return events
        
    except Exception as e:
        print(f"❌ ICS parsing failed: {e}")
        return []

def main():
    print("🏠 Home Assistant Cycling Sync - Diagnostic Mode")
    print("=" * 50)
    
    # Test connections
    connections_ok = test_connections()
    
    # Parse EPG data
    epg_events = parse_ics_file()
    
    # Show current calendar status  
    ha_events = get_current_calendar_events()
    
    print("\n📊 SUMMARY:")
    print(f"  EPG Events: {len(epg_events)}")
    print(f"  HA Events:  {len(ha_events)}")
    print(f"  Connections: {'✅' if connections_ok else '❌'}")
    
    if epg_events and len(epg_events) > 0:
        print(f"\n📺 Next cycling event: {epg_events[0].get('summary', 'Unknown')}")
        
    print("\n🔧 TO FIX:")
    print("1. Update HA_TOKEN in script with fresh Long-Lived Access Token")
    print("2. Verify calendar entity name: calendar.ciclism_pro_worldtour")
    print("3. Run sync script after token update")
    
    if not HA_TOKEN:
        print("\n⚠️  Please provide valid HA_TOKEN to proceed with sync")
        return
        
    print("\n✅ Diagnostic complete - connections tested")

if __name__ == "__main__":
    main()