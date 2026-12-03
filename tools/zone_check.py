#!/usr/bin/env python3
"""Diagnose Sperrzone (in Cloud Shell, Ordner ~/fs):
   python3 tools/zone_check.py            → die 3 zuletzt geänderten Spots + was die Kartendaten dort zeigen
   python3 tools/zone_check.py LAT LNG    → nur diese Stelle
Zeigt alle POIs und Flächen im Umkreis von 300 m mit class/subclass und Abstand sowie das Ergebnis der Sperrzonen-Prüfung."""
import json, os, subprocess, sys, urllib.request
P = 'projekt-fs'
B = f'https://firestore.googleapis.com/v1/projects/{P}/databases/(default)/documents'
def py(v):
    k, x = next(iter(v.items()))
    if k == 'mapValue': return {a: py(b) for a, b in x.get('fields', {}).items()}
    if k == 'integerValue': return int(x)
    if k == 'doubleValue': return float(x)
    if k == 'nullValue': return None
    return x
stellen = []
if len(sys.argv) == 3: stellen = [('Eingabe', float(sys.argv[1]), float(sys.argv[2]), None)]
else:
    T = subprocess.check_output(['gcloud', 'auth', 'print-access-token']).decode().strip()
    def get(path):
        r = urllib.request.Request(f'{B}/{path}', headers={'Authorization': 'Bearer ' + T, 'x-goog-user-project': P})
        return json.load(urllib.request.urlopen(r))
    alle = []
    for k in get('karten?pageSize=300').get('documents', []):
        kid = k['name'].split('/')[-1]
        for d in get(f'karten/{kid}/pins?pageSize=300').get('documents', []):
            f = {kk: py(v) for kk, v in d.get('fields', {}).items()}
            if isinstance(f.get('lat'), (int, float)): alle.append((d.get('updateTime', ''), f))
    for _, f in sorted(alle, key=lambda a: a[0], reverse=True)[:2]:
        stellen.append((f.get('name', '?'), float(f['lat']), float(f['lng']), {'pub': bool(f.get('pub')), 'pubSperre': f.get('pubSperre')}))
js = r"""
const g = require('./functions/geo.js'); const { VectorTile } = require('@mapbox/vector-tile'); const Pbf = require('pbf');
const [lat, lng] = process.argv.slice(1).map(Number);
(async () => {
  const tj = await (await fetch('https://tiles.openfreemap.org/planet')).json();
  const out = [];
  for (const [x, y] of g.kachelnUm(lat, lng, 300)) {
    const r = await fetch(tj.tiles[0].replace('{z}', 14).replace('{x}', x).replace('{y}', y)); if (!r.ok) continue;
    const t = new VectorTile(new Pbf(Buffer.from(await r.arrayBuffer())));
    for (const name of ['poi', 'landuse', 'building', 'landcover', 'park']) { const l = t.layers[name]; if (!l) continue;
      for (let i = 0; i < l.length; i++) { const f = l.feature(i), geo = f.toGeoJSON(x, y, 14).geometry, m = g.abstand(geo, lat, lng);
        if (m <= 300 && (name !== 'building' || m <= 40)) out.push([Math.round(m), name, f.properties.class || '', f.properties.subclass || '', f.properties.name || '', geo.type]); } }
  }
  out.sort((a, b) => a[0] - b[0]);
  const wichtig = o => /school|kindergarten|childcare|playground|education/.test(o[2] + ' ' + o[3]) || /kita|kinder|kunter|schul|spiel/i.test(o[4]) || (o[1] === 'building' && o[0] <= 15);
  const seen = new Set();
  for (const o of out.filter(wichtig)) { const k = o.join('|'); if (seen.has(k)) continue; seen.add(k); console.log('  ' + String(o[0]).padStart(4) + ' m  ' + o.slice(1).join(' | ')); }
  console.log('  Ergebnis Sperrzone:', JSON.stringify(await g.sperrzone(lat, lng)));
})();
"""
for name, lat, lng, info in stellen:
    print(f'### {name}  {lat:.6f}, {lng:.6f}  {json.dumps(info, ensure_ascii=False) if info else ""}')
    subprocess.run(['node', '-e', js, str(lat), str(lng)], env={**os.environ, 'NODE_PATH': 'functions/node_modules'})
print('FERTIG-CHECK')
