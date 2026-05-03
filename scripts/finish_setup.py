#!/usr/bin/env python3
"""
Finalizează setup-ul după crearea manuală a calendarului
"""

import requests
import json
import time
import urllib3
from datetime import datetime
urllib3.disable_warnings()

# Configuration
HA_URL = "https://192.168.0.246:8123"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

def check_cycling_calendars():
    """Verifică calendare cycling disponibile"""
    print("📅 Checking for cycling calendars...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    
    try:
        response = requests.get(f"{HA_URL}/api/states", headers=headers, verify=False, timeout=10)
        
        if response.status_code == 200:
            states = response.json()
            calendars = [s['entity_id'] for s in states if s['entity_id'].startswith('calendar.')]
            
            # Caută calendare cu cycling/worldtour/clean
            cycling_calendars = [c for c in calendars if any(word in c.lower() for word in ['cycling', 'worldtour', 'clean'])]
            
            print(f"🚴 Found cycling calendars: {cycling_calendars}")
            
            if cycling_calendars:
                # Verifică care are evenimente
                for cal in cycling_calendars:
                    try:
                        cal_response = requests.get(f"{HA_URL}/api/states/{cal}", headers=headers, verify=False, timeout=5)
                        if cal_response.status_code == 200:
                            cal_data = cal_response.json()
                            message = cal_data.get('attributes', {}).get('message', '')
                            print(f"   {cal}: {message[:50]}...")
                            
                            if message and ('ciclism' in message.lower() or 'cycling' in message.lower()):
                                return cal
                    except:
                        continue
                
                return cycling_calendars[0]  # Fallback la primul
            else:
                print("❌ No cycling calendars found")
                return None
                
    except Exception as e:
        print(f"❌ Error checking entities: {e}")
        return None

def create_dashboard_card_file(calendar_entity):
    """Creează fișierul YAML pentru card"""
    print(f"🎨 Creating dashboard card config for: {calendar_entity}")
    
    yaml_content = f"""# Copy-paste în Home Assistant Dashboard Card Editor
# Înlocuiește tot conținutul cardului existent cu acest YAML

type: custom:button-card
entity: {calendar_entity}
name: >-
  [[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new
  Date().getHours() < 18)) ? '🟢 Live Now' : '🚴 Next Race'; ]]]
label: |-
  [[[
    var n = (entity.attributes.message || 'Itzulia Basque Country - Etapa 4').replace(/^Ciclism[\\s\\u00a0]*:[\\s\\u00a0]*/i, '');
    n = n.replace(/^\\[Eurosport [12] HD\\]\\s*/, '');
    n = n.replace(/Ţării Bascilor/g, 'Țării Bascilor');
    n = n.replace(/Turul Țării Bascilor/g, 'Itzulia Basque Country');
    n = n.replace(/Show-ul de ciclism/g, 'Cycling Show');
    var s = entity.attributes.start_time;
    if (!s) return '<b>' + n + '</b><br>În desfășurare (12:00 - 18:00)';
    var d = new Date(s), t = new Date();
    var i = d.toDateString() === t.toDateString();
    var ds = i ? 'Astăzi' : d.toLocaleDateString('ro-RO', {{day:'numeric', month:'short'}});
    var ts = d.toLocaleTimeString('ro-RO', {{hour:'2-digit', minute:'2-digit'}});
    var e = entity.attributes.end_time || '2026-04-11T18:00:00';
    var es = ' - ' + new Date(e).toLocaleTimeString('ro-RO', {{hour:'2-digit', minute:'2-digit'}});
    return '<b>' + n + '</b><br>' + ds + ' · ' + ts + es;
  ]]]
label_use_html: true
icon: >-
  [[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new
  Date().getHours() < 18)) ? 'mdi:flag-checkered' : 'mdi:bike-fast'; ]]]
show_label: true
show_icon: true
color: >-
  [[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new
  Date().getHours() < 18)) ? 'rgb(0, 200, 83)' : 'rgb(255, 140, 0)'; ]]]
styles:
  card:
    - background: >-
        [[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new
        Date().getHours() < 18)) ? 'linear-gradient(135deg, rgba(0,200,83,0.12),
        rgba(0,255,100,0.04))' : 'linear-gradient(135deg, rgba(255,140,0,0.12),
        rgba(255,200,0,0.04))'; ]]]
    - border-radius: 12px
    - padding: 16px 20px
  name:
    - font-size: 11px
    - color: var(--secondary-text-color)
    - text-transform: uppercase
    - font-weight: bold
  label:
    - font-size: 14px
    - color: var(--primary-text-color)
    - line-height: 1.4
  icon:
    - width: 22px
"""
    
    with open('/home/george/Forex BOT New/cycling_card_final.yaml', 'w', encoding='utf-8') as f:
        f.write(yaml_content)
    
    return '/home/george/Forex BOT New/cycling_card_final.yaml'

def main():
    print("🏁 FINALIZARE SETUP CYCLING CALENDAR")
    print("=" * 50)
    
    # Caută calendarul cycling
    calendar_entity = check_cycling_calendars()
    
    if not calendar_entity:
        print("\n❌ Nu am găsit calendarul cycling!")
        print("Asigură-te că ai creat integrarea ICS Calendar în HA")
        print("cu URL: http://192.168.0.146:8081/cycling_eurosport.ics")
        return 1
    
    print(f"✅ Found cycling calendar: {calendar_entity}")
    
    # Creează fișierul pentru card
    yaml_file = create_dashboard_card_file(calendar_entity)
    
    print("\n" + "=" * 50)
    print("🎯 SETUP COMPLET!")
    print(f"✅ Calendar: {calendar_entity}")
    print(f"✅ Card config: {yaml_file}")
    
    print("\n📋 ULTIMII PAȘI:")
    print("1. Mergi în Home Assistant Dashboard")
    print("2. Edit cardul Sports existent")
    print("3. Șterge tot conținutul")
    print("4. Copy-paste din fișierul: cycling_card_final.yaml")
    print("5. Save")
    
    print(f"\n🚴 Calendarul va afișa: 'Itzulia Basque Country' curat!")
    print(f"📧 Mesaj actual: {requests.get(f'{HA_URL}/api/states/{calendar_entity}', headers={'Authorization': f'Bearer {HA_TOKEN}'}, verify=False).json().get('attributes', {}).get('message', 'N/A')}")
    
    return 0

if __name__ == "__main__":
    exit(main())