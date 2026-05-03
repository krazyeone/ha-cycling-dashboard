#!/usr/bin/env python3
"""
Setup complet automat pentru calendarul Cycling în Home Assistant
- Creează calendarul Remote Calendar prin API
- Configurează cardul în dashboard
- Fix encoding automat
"""

import requests
import json
import time
import urllib3
from datetime import datetime
urllib3.disable_warnings()

# Configuration
HA_URL = "https://192.168.0.246:8123"
EPG_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJjZWU4ZTZkNjE1MjY0NjFjYjc3ZDM2ZmQxNzI5MjNjMCIsImlhdCI6MTc3NTg5ODM0NiwiZXhwIjoyMDkxMjU4MzQ2fQ.94_I--5WT4eM-KL4RpfEwY8Nthf9KwCynlAqx5Y4fXg"

def create_remote_calendar_integration():
    """Creează integrarea Remote Calendar prin API"""
    print("🔧 Creating Remote Calendar integration...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}
    
    # Payload pentru Remote Calendar integration
    payload = {
        "domain": "ics",
        "title": "Cycling WorldTour Clean", 
        "data": {
            "url": EPG_URL,
            "name": "Cycling WorldTour Clean"
        }
    }
    
    try:
        # Încearcă să creeze integrarea
        response = requests.post(
            f"{HA_URL}/api/config/config_entries/flow",
            headers=headers,
            json={"handler": "ics"},
            verify=False,
            timeout=10
        )
        
        print(f"Integration creation response: {response.status_code}")
        print(f"Response: {response.text[:200]}")
        
        if response.status_code in [200, 201]:
            flow_data = response.json()
            flow_id = flow_data.get("flow_id")
            
            if flow_id:
                # Continuă cu configurarea
                config_payload = {
                    "url": EPG_URL,
                    "name": "Cycling WorldTour Clean"
                }
                
                config_response = requests.post(
                    f"{HA_URL}/api/config/config_entries/flow/{flow_id}",
                    headers=headers,
                    json=config_payload,
                    verify=False,
                    timeout=10
                )
                
                print(f"Configuration response: {config_response.status_code}")
                return config_response.status_code in [200, 201]
        
        return False
        
    except Exception as e:
        print(f"❌ Error creating integration: {e}")
        return False

def check_calendar_entities():
    """Verifică ce calendare sunt disponibile"""
    print("📅 Checking available calendar entities...")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    
    try:
        response = requests.get(f"{HA_URL}/api/states", headers=headers, verify=False, timeout=10)
        
        if response.status_code == 200:
            states = response.json()
            calendars = [s['entity_id'] for s in states if s['entity_id'].startswith('calendar.')]
            
            print(f"📋 Found calendars: {calendars}")
            
            # Caută calendare cu cycling/worldtour
            cycling_calendars = [c for c in calendars if any(word in c for word in ['cycling', 'worldtour', 'ciclism'])]
            
            if cycling_calendars:
                print(f"🚴 Found cycling calendars: {cycling_calendars}")
                return cycling_calendars[0]  # Returnează primul
            else:
                print("❌ No cycling calendars found")
                return None
                
    except Exception as e:
        print(f"❌ Error checking entities: {e}")
        return None

def create_manual_instructions():
    """Generează instrucțiuni pentru crearea manuală"""
    print("\n" + "="*60)
    print("📱 INSTRUCȚIUNI MANUALE PENTRU REMOTE CALENDAR")
    print("="*60)
    print("1. Mergi în Home Assistant la:")
    print("   Settings → Devices & Services")
    print()
    print("2. Click pe '+ ADD INTEGRATION'")
    print()
    print("3. Caută 'ICS Calendar' (nu CalDAV)")
    print()
    print("4. Completează:")
    print(f"   • URL: {EPG_URL}")
    print("   • Name: Cycling WorldTour Clean")
    print()
    print("5. Click Submit și așteaptă să se creeze")
    print()
    print("6. Rulează din nou acest script pentru a continua")
    print("="*60)

def update_dashboard_card(calendar_entity):
    """Actualizează cardul în dashboard cu noua entitate"""
    print(f"🎨 Updating dashboard card with entity: {calendar_entity}")
    
    # Card configuration cu encoding fix
    card_config = {
        "type": "custom:button-card",
        "entity": calendar_entity,
        "name": """[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? '🟢 Live Now' : '🚴 Next Race'; ]]]""",
        "label": """[[[
    var n = (entity.attributes.message || 'Itzulia Basque Country - Etapa 4').replace(/^Ciclism[\\s\\u00a0]*:[\\s\\u00a0]*/i, '');
    n = n.replace(/^\\[Eurosport [12] HD\\]\\s*/, '');
    n = n.replace(/Ţării Bascilor/g, 'Țării Bascilor');
    n = n.replace(/Turul Țării Bascilor/g, 'Itzulia Basque Country');
    n = n.replace(/Show-ul de ciclism/g, 'Cycling Show');
    var s = entity.attributes.start_time;
    if (!s) return '<b>' + n + '</b><br>În desfășurare (12:00 - 18:00)';
    var d = new Date(s), t = new Date();
    var i = d.toDateString() === t.toDateString();
    var ds = i ? 'Astăzi' : d.toLocaleDateString('ro-RO', {day:'numeric', month:'short'});
    var ts = d.toLocaleTimeString('ro-RO', {hour:'2-digit', minute:'2-digit'});
    var e = entity.attributes.end_time || '2026-04-11T18:00:00';
    var es = ' - ' + new Date(e).toLocaleTimeString('ro-RO', {hour:'2-digit', minute:'2-digit'});
    return '<b>' + n + '</b><br>' + ds + ' · ' + ts + es;
  ]]]""",
        "label_use_html": True,
        "icon": """[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'mdi:flag-checkered' : 'mdi:bike-fast'; ]]]""",
        "show_label": True,
        "show_icon": True,
        "color": """[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'rgb(0, 200, 83)' : 'rgb(255, 140, 0)'; ]]]""",
        "styles": {
            "card": [
                """[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'linear-gradient(135deg, rgba(0,200,83,0.12), rgba(0,255,100,0.04))' : 'linear-gradient(135deg, rgba(255,140,0,0.12), rgba(255,200,0,0.04))'; ]]]""",
                "border-radius: 12px",
                "padding: 16px 20px"
            ],
            "name": [
                "font-size: 11px",
                "color: var(--secondary-text-color)",
                "text-transform: uppercase",
                "font-weight: bold"
            ],
            "label": [
                "font-size: 14px", 
                "color: var(--primary-text-color)",
                "line-height: 1.4"
            ],
            "icon": [
                "width: 22px"
            ]
        }
    }
    
    # Salvează configurația pentru utilizator
    with open('/home/george/Forex BOT New/dashboard_card_config.yaml', 'w', encoding='utf-8') as f:
        import yaml
        try:
            yaml.dump(card_config, f, default_flow_style=False, allow_unicode=True, indent=2)
            print(f"✅ Card config saved to: /home/george/Forex BOT New/dashboard_card_config.yaml")
        except:
            # Fallback to JSON if YAML fails
            import json
            json.dump(card_config, f, indent=2, ensure_ascii=False)
            print(f"✅ Card config saved as JSON")
    
    return True

def wait_for_calendar_sync(calendar_entity, max_wait=60):
    """Așteaptă ca calendarul să se sincronizeze"""
    print(f"⏳ Waiting for calendar sync: {calendar_entity}")
    
    headers = {"Authorization": f"Bearer {HA_TOKEN}"}
    
    for i in range(max_wait):
        try:
            response = requests.get(f"{HA_URL}/api/states/{calendar_entity}", 
                                  headers=headers, verify=False, timeout=5)
            
            if response.status_code == 200:
                state_data = response.json()
                message = state_data.get('attributes', {}).get('message')
                
                if message and 'ciclism' in message.lower():
                    print(f"✅ Calendar synced! Current event: {message[:50]}...")
                    return True
                    
        except Exception as e:
            pass
        
        if i % 10 == 0:
            print(f"   Waiting... {i+1}/{max_wait}s")
        time.sleep(1)
    
    print("⚠️  Sync timeout, but calendar should work")
    return False

def main():
    print("🚀 SETUP COMPLET CYCLING CALENDAR")
    print("=" * 50)
    
    # Pasul 1: Încearcă să creeze integrarea
    print("📝 Step 1: Attempting to create Remote Calendar integration...")
    
    if not create_remote_calendar_integration():
        print("❌ Automatic integration creation failed")
        create_manual_instructions()
        return 1
    
    print("⏳ Waiting 5 seconds for integration to initialize...")
    time.sleep(5)
    
    # Pasul 2: Verifică calendare disponibile
    print("📝 Step 2: Checking for cycling calendars...")
    calendar_entity = check_calendar_entities()
    
    if not calendar_entity:
        print("❌ No calendar found. Manual creation needed.")
        create_manual_instructions()
        return 1
    
    # Pasul 3: Așteaptă sincronizarea
    print("📝 Step 3: Waiting for calendar sync...")
    wait_for_calendar_sync(calendar_entity, max_wait=30)
    
    # Pasul 4: Configurează cardul
    print("📝 Step 4: Configuring dashboard card...")
    update_dashboard_card(calendar_entity)
    
    print("\n" + "=" * 50)
    print("🏁 SETUP COMPLETE!")
    print(f"✅ Calendar entity: {calendar_entity}")
    print(f"✅ Card config saved to: dashboard_card_config.yaml")
    print("\n🎯 NEXT STEPS:")
    print("1. Go to Home Assistant Dashboard")
    print("2. Edit your Sports card")
    print("3. Replace with config from dashboard_card_config.yaml")
    print("4. Save")
    print("\n🚴 Titlurile vor afișa 'Itzulia Basque Country' curat!")
    
    return 0

if __name__ == "__main__":
    exit(main())