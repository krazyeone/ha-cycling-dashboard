#!/usr/bin/env python3
import requests, re
from datetime import datetime, timedelta
import urllib3
urllib3.disable_warnings()

ICS_URL = "http://192.168.0.146:8081/cycling_eurosport.ics"
HA_URL  = "https://192.168.0.246:8123"
TOKEN   = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiIzMzY1NzQ5MGNmODg0ZTdkOTE1MGE2OGYyZmUyMzE0ZCIsImlhdCI6MTc3NTkwNTEyMSwiZXhwIjoyMDkxMjY1MTIxfQ.ubpetbi_28WZBRQmaqw2nzy_zGIMr_avvM7u9xoDo0M"

NAME_MAP = {
    'Turul Ţării Bascilor': 'Itzulia Basque Country',
    'Turul Țării Bascilor': 'Itzulia Basque Country',
    'Turul Flandrei - Masculin': 'Tour of Flanders',
    'Paris Roubaix - Dueluri în infern': 'Paris-Roubaix Highlights',
    'Paris Roubaix': 'Paris-Roubaix',
    'Show-ul de ciclism': 'Cycling Show',
}
STAGE_MAP = {
    'prima':'Stage 1','doua':'Stage 2','treia':'Stage 3','patra':'Stage 4',
    'cincea':'Stage 5','șasea':'Stage 6','șaptea':'Stage 7','opta':'Stage 8',
    'noua':'Stage 9','zecea':'Stage 10'
}
SKIP = ['cycling show', 'show-ul', 'highlights', 'dueluri', 'infern']

def clean_name(s):
    s = s.replace('Ciclism: ', '').replace('Ciclism : ', '').strip().rstrip(' -').strip()
    for k, v in NAME_MAP.items():
        s = s.replace(k, v)
    s = re.sub(r'Etapa a (\w+)', lambda m: STAGE_MAP.get(m.group(1).lower(), m.group(0)), s)
    s = re.sub(r'Etapa (\d+)', r'Stage \1', s)
    return s.strip()

ics = requests.get(ICS_URL, timeout=5).text
now = datetime.now()

events = []
lines = ics.splitlines()
i = 0
while i < len(lines):
    if lines[i].startswith('BEGIN:VEVENT'):
        ev = {}
        while i < len(lines) and not lines[i].startswith('END:VEVENT'):
            for key in ('DTSTART', 'DTEND', 'SUMMARY'):
                if lines[i].startswith(key + ':'):
                    ev[key] = lines[i].split(':', 1)[1].strip()
            i += 1
        if 'DTSTART' in ev and 'SUMMARY' in ev:
            try:
                start = datetime.strptime(ev['DTSTART'], '%Y%m%dT%H%M%S')
                end = datetime.strptime(ev.get('DTEND', ev['DTSTART']), '%Y%m%dT%H%M%S')
                if end < start:
                    end += timedelta(days=1)
                if start > now and end > start and start.hour >= 6:
                    name = clean_name(ev['SUMMARY'])
                    if len(name) >= 8 and not any(x in name.lower() for x in SKIP):
                        events.append((start, end, name))
            except:
                pass
    i += 1

events.sort()

# Pick the event with the longest duration in the next 48h (= main live race)
cutoff = now + timedelta(hours=48)
candidates = [(s, e, n) for s, e, n in events if s <= cutoff]
chosen = max(candidates, key=lambda x: (x[1] - x[0])) if candidates else None

if chosen:
    s, e, name = chosen
    today    = now.date()
    tomorrow = today + timedelta(days=1)
    if s.date() == today:
        day = "Astăzi"
    elif s.date() == tomorrow:
        day = "Mâine"
    else:
        day = s.strftime("%d %b")
    value = f"Next  ·  {name}  ·  {day} {s.strftime('%H:%M')}"
else:
    value = "No upcoming races"

requests.post(
    f"{HA_URL}/api/services/input_text/set_value",
    headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"},
    json={"entity_id": "input_text.next_cycling_race", "value": value},
    verify=False
)
print(value)
