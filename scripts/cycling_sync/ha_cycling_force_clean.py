#!/usr/bin/env python3
"""
Home Assistant Calendar - FORCE CLEAN & REBUILD
Șterge BRUTAL toate evenimentele și reconstituie doar cu encoding corect
"""

import requests
import json
from datetime import datetime, timedelta
import urllib3
urllib3.disable_warnings()

# Configuration
HA_URL = "https://192.168.0.246:8123"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

CALENDAR_ENTITY = "calendar.ciclism_pro_worldtour"

def nuclear_purge():
    """BRUTAL DELETE - șterge TOATE evenimentele dintr-o perioadă mare"""
    print("☢️  NUCLEAR PURGE - deleting ALL calendar events...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    
    # Get o perioadă foarte mare (30 zile înapoi, 60 zile înainte)
    now = datetime.now()
    start_date = (now - timedelta(days=30)).strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=60)).strftime("%Y-%m-%d")
    
    try:
        # Get TOATE evenimentele
        url = f"{HA_URL}/api/calendars/{CALENDAR_ENTITY}?start={start_date}&end={end_date}"
        response = requests.get(url, headers=headers, verify=False, timeout=15)
        
        if response.status_code != 200:
            print(f"❌ Failed to get events: {response.status_code}")
            return False
            
        events = response.json()
        total_events = len(events)
        print(f"🎯 Found {total_events} events to DELETE")
        
        if total_events == 0:
            print("✅ Calendar already empty")
            return True
        
        # Delete în batches pentru a evita timeout
        deleted_count = 0
        failed_count = 0
        
        for i, event in enumerate(events, 1):
            try:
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
                        timeout=8
                    )
                    
                    if delete_response.status_code == 200:
                        deleted_count += 1
                        if i % 10 == 0:  # Progress每10事件
                            print(f"   Progress: {i}/{total_events} deleted")
                    else:
                        failed_count += 1
                        if failed_count <= 3:  # Show first 3 failures only
                            print(f"   ❌ Failed to delete event {i}: {delete_response.status_code}")
                else:
                    print(f"   ⚠️  Event {i} has no UID, skipping")
                    
            except Exception as e:
                failed_count += 1
                if failed_count <= 3:
                    print(f"   ❌ Exception deleting event {i}: {e}")
        
        print(f"🗑️  NUCLEAR PURGE COMPLETE:")
        print(f"   ✅ Deleted: {deleted_count}")
        print(f"   ❌ Failed: {failed_count}")
        print(f"   📊 Total: {total_events}")
        
        return deleted_count > 0
        
    except Exception as e:
        print(f"❌ Nuclear purge failed: {e}")
        return False

def verify_clean():
    """Verifică că calendarul e chiar gol"""
    print("🔍 Verifying calendar is clean...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    now = datetime.now()
    start_date = now.strftime("%Y-%m-%d")
    end_date = (now + timedelta(days=7)).strftime("%Y-%m-%d")
    
    try:
        url = f"{HA_URL}/api/calendars/{CALENDAR_ENTITY}?start={start_date}&end={end_date}"
        response = requests.get(url, headers=headers, verify=False, timeout=10)
        
        if response.status_code == 200:
            events = response.json()
            count = len(events)
            print(f"📊 Calendar now has {count} events")
            
            if count == 0:
                print("✅ Calendar is completely CLEAN!")
                return True
            else:
                print(f"⚠️  Calendar still has {count} events remaining")
                # Show sample of remaining events
                for i, event in enumerate(events[:3], 1):
                    summary = event.get('summary', 'No title')[:50]
                    print(f"   {i}. {summary}")
                return False
        else:
            print(f"❌ Verification failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Verification error: {e}")
        return False

def main():
    print("☢️  HOME ASSISTANT CALENDAR - NUCLEAR CLEAN")
    print("=" * 55)
    print("🚨 WARNING: This will DELETE ALL cycling events!")
    print("   Use this to fix mixed old/new encoding issues")
    print("=" * 55)
    
    # Step 1: Nuclear purge
    success = nuclear_purge()
    
    if not success:
        print("❌ Nuclear purge failed, aborting")
        return 1
    
    # Step 2: Wait a moment for HA to process
    print("\n⏳ Waiting 3 seconds for HA to process...")
    import time
    time.sleep(3)
    
    # Step 3: Verify clean
    is_clean = verify_clean()
    
    print("\n" + "=" * 55)
    if is_clean:
        print("🏁 NUCLEAR CLEAN SUCCESSFUL")
        print("✅ Calendar is completely empty")
        print("📝 Next step: Run ha_cycling_sync_with_replays.py")
        print("   to populate with clean, correctly encoded events")
        return 0
    else:
        print("❌ NUCLEAR CLEAN INCOMPLETE")
        print("   Some events may still remain")
        print("   Try running this script again")
        return 1

if __name__ == "__main__":
    exit(main())