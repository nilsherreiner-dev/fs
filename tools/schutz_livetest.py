#!/usr/bin/env python3
"""Einmalig nach dem Deploy (in Cloud Shell, im Ordner ~/fs):  python3 tools/schutz_livetest.py
1. Trägt bei allen öffentlichen Orten die Liste der Konten nach (orte/{id}.uids, für „Blockieren“).
2. Prüft live: Wortfilter, Sperrzone an einem echten Spielplatz, Fernschalter lesbar, Blockier-Regeln.
Alle Testdaten (Karte _livetest, Nutzer _livetest_a, Wegwerf-Konto) werden danach gelöscht."""
import json, subprocess, time, urllib.request, urllib.error, random, string
P = 'projekt-fs'
B = f'https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents'
KEY = 'AIzaSyBi8vKQETOYjboNPN72zPrSsuZQLUGOKqI'
T = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
def req(m, url, body=None, tok=T, key=False):
    h = {'Content-Type': 'application/json'}
    if tok: h['Authorization'] = 'Bearer ' + tok
    if tok == T: h['x-goog-user-project'] = P
    if key: h['Referer'] = 'https://app.geheimespots.de/'
    r = urllib.request.Request(url, method=m, data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read() or b'{}')
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b'{}')
def val(v):
    if v is None: return {'nullValue': None}
    if isinstance(v, bool): return {'booleanValue': v}
    if isinstance(v, int): return {'integerValue': str(v)}
    if isinstance(v, float): return {'doubleValue': v}
    if isinstance(v, dict): return {'mapValue': {'fields': {k: val(x) for k, x in v.items()}}}
    if isinstance(v, list): return {'arrayValue': {'values': [val(x) for x in v]}}
    return {'stringValue': str(v)}
def py(v):
    k, x = next(iter(v.items()))
    if k == 'mapValue': return {a: py(b) for a, b in x.get('fields', {}).items()}
    if k == 'arrayValue': return [py(b) for b in x.get('values', [])]
    if k == 'integerValue': return int(x)
    if k == 'doubleValue': return float(x)
    if k == 'nullValue': return None
    return x
def put(path, d): return req('PATCH', f'{B}/{path}', {'fields': {k: val(v) for k, v in d.items()}})
def get(path):
    s, r = req('GET', f'{B}/{path}'); return {k: py(v) for k, v in r.get('fields', {}).items()} if s == 200 else None
def dele(path): req('DELETE', f'{B}/{path}')
def where(col, f, v):
    s, r = req('POST', f'{B}:runQuery', {'structuredQuery': {'from': [{'collectionId': col}], 'where': {'fieldFilter': {'field': {'fieldPath': f}, 'op': 'EQUAL', 'value': val(v)}}}})
    return [(x['document']['name'].split('/')[-1], {k: py(v) for k, v in x['document'].get('fields', {}).items()}) for x in r if 'document' in x]
def wait(cond, sec=60):
    for _ in range(sec // 3):
        r = cond()
        if r: return r
        time.sleep(3)
    return None
ok = lambda c, m: print(('OK   ' if c else 'FAIL ') + m)

# 1. Konten je Ort nachtragen
s, r = req('GET', f'{B}/orte?pageSize=300')
n = 0
for d in r.get('documents', []):
    oid = d['name'].split('/')[-1]
    uids = sorted({e.get('uid') for _, e in where('oeffentlich', 'ort', oid) if isinstance(e.get('uid'), str)})
    s2, _ = req('PATCH', f'{B}/orte/{oid}?updateMask.fieldPaths=uids', {'fields': {'uids': val(uids)}}); n += s2 == 200
print(n, 'Orte mit Kontenliste versehen')

# 2a. Wortfilter
put('nutzer/_livetest_a', {'name': 'Testperson', 'photo': ''})
put('karten/_livetest/pins/w1', {'name': 'Geile Fick-Bank', 'desc': '', 'address': '', 'lat': 10.0, 'lng': 10.0, 'photo': '', 'r': {'g': 8, 'a': 6, 'u': 10}, 'rs': 10, 'pub': '_livetest_a'})
p = wait(lambda: (get('karten/_livetest/pins/w1') or {}).get('pubSperre'))
ok(p and p.get('art') == 'wort' and not where('oeffentlich', 'uid', '_livetest_a'), f'Wortfilter: nicht öffentlich, Grund am Spot ({p})')

# 2b. Sperrzone: echten Spielplatz aus den Kartendaten in Mainz suchen, Spot 80 m daneben setzen
js = ("const g=require('./functions/geo.js');(async()=>{for(const [x,y] of [[8567,5557],[8568,5557],[8567,5558],[8566,5557]]){"
      "const f=(await g._kachel(x,y)).find(z=>z.typ==='playground'&&z.geo.type==='Point');if(f){console.log(JSON.stringify(f.geo.coordinates));return;}}console.log('null');})()")
pt = json.loads(subprocess.check_output(['node', '-e', js], env={**__import__('os').environ, 'NODE_PATH': 'functions/node_modules'}).decode().strip())
if pt:
    lng, lat = pt
    put('karten/_livetest/pins/z1', {'name': 'Wiese', 'desc': '', 'address': '', 'lat': lat + 80 / 111320, 'lng': lng, 'photo': '', 'r': {'g': 8, 'a': 6, 'u': 10}, 'rs': 10, 'pub': '_livetest_a'})
    p = wait(lambda: (get('karten/_livetest/pins/z1') or {}).get('pubSperre'))
    ok(p and p.get('art') == 'zone' and p.get('m', 999) <= 100, f'Sperrzone: 80 m neben einem Spielplatz ({p})')
else: ok(False, 'Kein Spielplatz in den Kartendaten gefunden (Test übersprungen)')

# 2c. Fernschalter ohne Anmeldung lesbar (404 = noch nicht angelegt ist auch richtig)
s, _ = req('GET', f'{B}/konfig/app?key={KEY}', tok=None, key=True)
ok(s in (200, 404), f'Fernschalter konfig/app ohne Anmeldung lesbar (HTTP {s})')

# 2d. Blockier-Regeln mit Wegwerf-Konto
email = 'blocktest-' + ''.join(random.choices(string.ascii_lowercase, k=6)) + '@example.com'
s, u = req('POST', f'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={KEY}', {'email': email, 'password': 'test-123456', 'returnSecureToken': True}, tok=None, key=True)
tok, uid = u['idToken'], u['localId']
ts = lambda path: {'update': {'name': f'projects/{P}/databases/(default)/documents/{path}', 'fields': {}}, 'updateTransforms': [{'fieldPath': 'at', 'setToServerValue': 'REQUEST_TIME'}]}
s1, _ = req('POST', f'{B}:commit', {'writes': [ts(f'nutzer/{uid}/blockiert/_livetest_a')]}, tok=tok, key=True)
s2, _ = req('POST', f'{B}:commit', {'writes': [ts(f'nutzer/{uid}/blockiert/{uid}')]}, tok=tok, key=True)
s3, _ = req('POST', f'{B}:commit', {'writes': [ts(f'nutzer/_livetest_a/blockiert/xyz')]}, tok=tok, key=True)
ok(s1 == 200 and s2 == 403 and s3 == 403, f'Blockieren: andere ja ({s1}), sich selbst nein ({s2}), für Fremde nein ({s3})')
req('DELETE', f'{B}/nutzer/{uid}/blockiert/_livetest_a', tok=tok, key=True)
req('POST', f'https://identitytoolkit.googleapis.com/v1/accounts:delete?key={KEY}', {'idToken': tok}, tok=None, key=True)

# Aufräumen
for pid in ('w1', 'z1'): dele(f'karten/_livetest/pins/{pid}')
time.sleep(3); dele('nutzer/_livetest_a'); dele('karten/_livetest')
print('FERTIG-LIVETEST')
