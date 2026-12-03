/* Sperrzonen für die öffentliche Karte: kein Teilen im Umkreis von 200 m um Schulen, Kitas und Spielplätze.
 * Datenquelle sind die OpenFreeMap-Vektorkacheln (OpenMapTiles-Schema, Zoom 14) – dieselben Daten wie die Karte in der App.
 *  - Layer „poi“: Punkte mit subclass school / kindergarten / childcare / playground
 *  - Layer „landuse“: Flächen mit class school / kindergarten / playground
 * Die Logik in index.html (zonePruefen) ist dieselbe; dort dient sie nur als Vorab-Hinweis, entscheidend ist der Server. */
const { VectorTile } = require('@mapbox/vector-tile');
const Pbf = require('pbf');

const ZONE_M = 200, ZONE_PRIVAT_M = 100, Z = 14; // öffentlich teilen: 200 m, Spots überhaupt (auch privat): 100 m
const POI = new Set(['school', 'kindergarten', 'childcare', 'playground']);
const FLAECHE = new Set(['school', 'kindergarten', 'playground', 'education']); // education = landuse=education (Schulgelände)
const TYP = { school: 'Schule', education: 'Schule', kindergarten: 'Kita', childcare: 'Kita', playground: 'Spielplatz' };

let tj = null;
const cache = new Map(); // Kachel → Merkmale (je Funktionsinstanz)
async function kachel(x, y, holen = fetch) {
  const k = x + '/' + y; if (cache.has(k)) return cache.get(k);
  const p = (async () => {
    if (!tj) { const r0 = await holen('https://tiles.openfreemap.org/planet'); if (!r0.ok) throw new Error('TileJSON: HTTP ' + r0.status); tj = await r0.json(); }
    const r = await holen(tj.tiles[0].replace('{z}', Z).replace('{x}', x).replace('{y}', y));
    if (r.status === 404) return [];
    if (!r.ok) throw new Error('Kachel ' + k + ': HTTP ' + r.status);
    const t = new VectorTile(new Pbf(Buffer.from(await r.arrayBuffer()))), out = [];
    for (const [name, pruef] of [['poi', f => POI.has(f.properties.subclass) ? f.properties.subclass : POI.has(f.properties.class) ? f.properties.class : null], ['landuse', f => FLAECHE.has(f.properties.class) ? f.properties.class : null]]) {
      const l = t.layers[name]; if (!l) continue;
      for (let i = 0; i < l.length; i++) {
        const f = l.feature(i), typ = pruef(f); if (!typ) continue;
        out.push({ typ, name: String(f.properties['name:de'] || f.properties.name || ''), geo: f.toGeoJSON(x, y, Z).geometry });
      }
    }
    return out;
  })();
  cache.set(k, p); if (cache.size > 200) cache.delete(cache.keys().next().value);
  p.catch(() => cache.delete(k));
  return p;
}
function kachelnUm(lat, lng, m) {
  const n = 2 ** Z, d = m / 111320, dl = d / Math.cos(lat * Math.PI / 180);
  const tx = lo => Math.floor((lo + 180) / 360 * n), ty = la => Math.floor((1 - Math.log(Math.tan(la * Math.PI / 180) + 1 / Math.cos(la * Math.PI / 180)) / Math.PI) / 2 * n);
  const s = new Set();
  for (const la of [lat - d, lat + d]) for (const lo of [lng - dl, lng + dl]) s.add(tx(lo) + '/' + ty(la));
  return [...s].map(t => t.split('/').map(Number));
}
// Abstand in Metern vom Punkt zu einer GeoJSON-Geometrie (0 = innerhalb einer Fläche)
function abstand(geo, lat, lng) {
  const k = Math.cos(lat * Math.PI / 180) * 111320, M = 111320;
  const xy = ([lo, la]) => [(lo - lng) * k, (la - lat) * M];
  const seg = (a, b) => { const dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy; const t = L2 ? Math.max(0, Math.min(1, -(a[0] * dx + a[1] * dy) / L2)) : 0; return Math.hypot(a[0] + t * dx, a[1] + t * dy); };
  const ring = r => { let best = Infinity, inn = false; const p = r.map(xy); for (let i = 0, j = p.length - 1; i < p.length; j = i++) { best = Math.min(best, seg(p[j], p[i])); if ((p[i][1] > 0) !== (p[j][1] > 0) && 0 < (p[j][0] - p[i][0]) * (0 - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) inn = !inn; } return { best, inn }; };
  const poly = rs => { const a = ring(rs[0]); if (a.inn && !rs.slice(1).some(h => ring(h).inn)) return 0; return Math.min(...rs.map(r => ring(r).best)); };
  switch (geo.type) {
    case 'Point': return Math.hypot(...xy(geo.coordinates));
    case 'MultiPoint': return Math.min(...geo.coordinates.map(c => Math.hypot(...xy(c))));
    case 'Polygon': return poly(geo.coordinates);
    case 'MultiPolygon': return Math.min(...geo.coordinates.map(poly));
    case 'LineString': { const p = geo.coordinates.map(xy); let b = Infinity; for (let i = 1; i < p.length; i++) b = Math.min(b, seg(p[i - 1], p[i])); return b; }
    default: return Infinity;
  }
}
/* null = frei; sonst { typ: 'Schule' | 'Kita' | 'Spielplatz', name, m } (nächste Fundstelle) */
async function sperrzone(lat, lng, holen = fetch, radius = ZONE_M) {
  const feats = (await Promise.all(kachelnUm(lat, lng, radius).map(([x, y]) => kachel(x, y, holen)))).flat();
  let best = null;
  for (const f of feats) { const m = abstand(f.geo, lat, lng); if (m <= radius && (!best || m < best.m)) best = { typ: TYP[f.typ], name: f.name.slice(0, 80), m: Math.round(m) }; }
  return best;
}
module.exports = { sperrzone, abstand, kachelnUm, ZONE_M, ZONE_PRIVAT_M, _kachel: kachel, _cache: cache, _reset: () => { tj = null; cache.clear(); } };
