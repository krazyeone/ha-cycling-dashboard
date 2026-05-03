#!/usr/bin/env python3
"""
Repopulează calendarul existent cu evenimente curate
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

# Folosește calendarul existent din România (să vezi dacă funcționează)
CALENDAR_ENTITY = "calendar.romania"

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

def create_local_calendar():
    """Încearcă să creeze un calendar local prin configuration.yaml"""
    
    calendar_config = """
# Adaugă la configuration.yaml și restart Home Assistant:

calendar:
  - platform: local
    name: "Cycling WorldTour Clean"
    file: "cycling_worldtour.ics"
"""
    
    print("📝 CONFIGURATION NEEDED:")
    print("=" * 50)
    print(calendar_config)
    print("=" * 50)
    
    return False

def test_calendar_creation():
    """Test crearea unui eveniment de test"""
    print("🧪 Testing calendar creation...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    
    # Încearcă să creeze un eveniment de test
    test_payload = {
        "entity_id": CALENDAR_ENTITY,
        "summary": "🚴 Test Cycling Event",
        "description": "Test event cu encoding curat",
        "start_date_time": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+03:00"),
        "end_date_time": (datetime.now() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S+03:00")
    }
    
    try:
        response = requests.post(
            f"{HA_URL}/api/services/calendar/create_event",
            headers=headers,
            json=test_payload,
            verify=False,
            timeout=10
        )
        
        print(f"Test response: {response.status_code}")
        print(f"Response text: {response.text}")
        
        if response.status_code == 200:
            print("✅ Calendar creation works!")
            return True
        else:
            print(f"❌ Calendar creation failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

def main():
    print("🔧 FIXING EXISTING CALENDAR")
    print("=" * 40)
    
    # Test dacă putem crea evenimente
    if not test_calendar_creation():
        print("\n⚠️  Cannot create events directly.")
        print("Need to create calendar through Home Assistant UI:")
        print("\n📱 MANUAL STEPS:")
        print("1. Go to Settings → Devices & Services")
        print("2. Add Integration → Local Calendar")
        print("3. Name: 'Cycling WorldTour Clean'")
        print("4. Save")
        print("5. Run this script again")
        return 1
    
    print("✅ Ready to populate calendar")
    return 0

if __name__ == "__main__":
    exit(main())