"""
Adaugă cycling card în HA Dashboard via WebSocket API.
Adaugă cardul în prima view disponibilă.
"""
import asyncio
import json
import ssl
import websockets
import yaml

HA_URL = "wss://192.168.0.246:8123/api/websocket"
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiIzMzY1NzQ5MGNmODg0ZTdkOTE1MGE2OGYyZmUyMzE0ZCIsImlhdCI6MTc3NTkwNTEyMSwiZXhwIjoyMDkxMjY1MTIxfQ.ubpetbi_28WZBRQmaqw2nzy_zGIMr_avvM7u9xoDo0M"

CARD_CONFIG = {
    "type": "custom:button-card",
    "entity": "calendar.cycling_worldtour_clean",
    "name": "[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? '🟢 Live Now' : '🚴 Next Race'; ]]]",
    "label": "[[[  var n = (entity.attributes.message || 'Itzulia Basque Country - Etapa 4').replace(/^Ciclism[\\s\\u00a0]*:[\\s\\u00a0]*/i, '');  n = n.replace(/^\\[Eurosport [12] HD\\]\\s*/, '');  n = n.replace(/Ţării Bascilor/g, 'Țării Bascilor');  n = n.replace(/Turul Țării Bascilor/g, 'Itzulia Basque Country');  n = n.replace(/Show-ul de ciclism/g, 'Cycling Show');  var s = entity.attributes.start_time;  if (!s) return '<b>' + n + '</b><br>În desfășurare (12:00 - 18:00)';  var d = new Date(s), t = new Date();  var i = d.toDateString() === t.toDateString();  var ds = i ? 'Astăzi' : d.toLocaleDateString('ro-RO', {day:'numeric', month:'short'});  var ts = d.toLocaleTimeString('ro-RO', {hour:'2-digit', minute:'2-digit'});  var e = entity.attributes.end_time || '2026-04-11T18:00:00';  var es = ' - ' + new Date(e).toLocaleTimeString('ro-RO', {hour:'2-digit', minute:'2-digit'});  return '<b>' + n + '</b><br>' + ds + ' · ' + ts + es; ]]]",
    "label_use_html": True,
    "icon": "[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'mdi:flag-checkered' : 'mdi:bike-fast'; ]]]",
    "show_label": True,
    "show_icon": True,
    "color": "[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'rgb(0, 200, 83)' : 'rgb(255, 140, 0)'; ]]]",
    "styles": {
        "card": [
            {"background": "[[[ return (entity.state === 'on' || (new Date().getHours() >= 12 && new Date().getHours() < 18)) ? 'linear-gradient(135deg, rgba(0,200,83,0.12), rgba(0,255,100,0.04))' : 'linear-gradient(135deg, rgba(255,140,0,0.12), rgba(255,200,0,0.04))'; ]]]"},
            {"border-radius": "12px"},
            {"padding": "16px 20px"}
        ],
        "name": [
            {"font-size": "11px"},
            {"color": "var(--secondary-text-color)"},
            {"text-transform": "uppercase"},
            {"font-weight": "bold"}
        ],
        "label": [
            {"font-size": "14px"},
            {"color": "var(--primary-text-color)"},
            {"line-height": "1.4"}
        ],
        "icon": [
            {"width": "22px"}
        ]
    }
}


async def add_card():
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE

    msg_id = 1

    async with websockets.connect(HA_URL, ssl=ssl_ctx) as ws:
        # 1. Auth phase
        msg = json.loads(await ws.recv())
        print(f"← {msg['type']}")
        assert msg["type"] == "auth_required"

        await ws.send(json.dumps({"type": "auth", "access_token": TOKEN}))
        msg = json.loads(await ws.recv())
        print(f"← {msg['type']}")
        assert msg["type"] == "auth_ok", f"Auth failed: {msg}"
        print("✅ Autentificat")

        # 2. Get current Lovelace config
        await ws.send(json.dumps({"id": msg_id, "type": "lovelace/config"}))
        msg_id += 1
        resp = json.loads(await ws.recv())
        print(f"← lovelace/config: {resp.get('type')} success={resp.get('success')}")

        if not resp.get("success"):
            print(f"❌ Nu pot lua config: {resp.get('error')}")
            return

        config = resp["result"]
        views = config.get("views", [])
        print(f"   Dashboard are {len(views)} view(uri)")
        for i, v in enumerate(views):
            print(f"   View {i}: title='{v.get('title', v.get('path', '?'))}' cards={len(v.get('cards', []))}")

        # 3. Check if card already exists
        for view in views:
            for card in view.get("cards", []):
                entity = card.get("entity", "") or ""
                if "cycling_worldtour_clean" in entity:
                    print("⚠️  Cardul există deja în dashboard! Nu adaug duplicat.")
                    return

        # 4. Add card to first view
        if not views:
            print("❌ Nu există nicio view în dashboard")
            return

        target_view = 0
        if "cards" not in views[target_view]:
            views[target_view]["cards"] = []

        views[target_view]["cards"].append(CARD_CONFIG)
        print(f"➕ Card adăugat în view '{views[target_view].get('title', views[target_view].get('path', 'default'))}'")

        # 5. Save config back
        await ws.send(json.dumps({
            "id": msg_id,
            "type": "lovelace/config/save",
            "config": config
        }))
        msg_id += 1
        resp = json.loads(await ws.recv())
        print(f"← lovelace/config/save: success={resp.get('success')}")

        if resp.get("success"):
            print("✅ Card adăugat cu succes în HA Dashboard!")
        else:
            print(f"❌ Eroare la salvare: {resp.get('error')}")


if __name__ == "__main__":
    asyncio.run(add_card())
# this is just for testing
