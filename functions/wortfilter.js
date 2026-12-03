/* Wortfilter für öffentliche Texte (Name und Beschreibung eines geteilten Spots).
 * Diese Datei ist die Quelle. Der Block zwischen WORTFILTER-START und WORTFILTER-END
 * steht 1:1 auch in index.html (tools/wortfilter_sync.py kopiert ihn, der Test prüft das).
 * Ergebnis: null = in Ordnung, sonst { art: 'wort' | 'kontakt', treffer } */
/* WORTFILTER-START */
const WF = {
  // ganze Wörter (nach Normalisierung): nur genau dieses Wort
  wort: ['sex', 'hure', 'huren', 'titten', 'cunt', 'meth', 'koks', 'teen', 'teens'],
  // Wortanfänge: trifft auch Zusammensetzungen am Wortanfang (z. B. „ficken“, „Pornokino“)
  anfang: ['fick', 'gefickt', 'bums', 'porn', 'wichs', 'wixer', 'wixxer', 'hurensohn', 'arschloch', 'schlampe', 'nutte', 'fotze',
    'dildo', 'orgasm', 'orgie', 'gangbang', 'blowjob', 'handjob', 'dogging', 'swinger', 'sexdate', 'sextreff', 'sexparty', 'outdoorsex', 'parkplatzsex',
    'missgeburt', 'spasti', 'schwuchtel', 'kanake', 'kanacke', 'neger', 'nigger', 'nigga', 'faggot', 'retard', 'fuck', 'motherfuck', 'whore', 'slut', 'bitch',
    'hitler', 'nsdap', 'hakenkreuz', 'judensau', 'kokain', 'heroin', 'crystalmeth', 'dealer', 'minderjaehrig', 'jailbait', 'paedo', 'pedo', 'onlyfans'],
  // auch mitten im Wort und über Leerzeichen/Punkte hinweg („f.i.c.k.e.n“): nur lange, eindeutige Begriffe
  ueberall: ['ficken', 'gefickt', 'hurensohn', 'arschloch', 'wichser', 'gangbang', 'blowjob', 'motherfucker', 'hakenkreuz', 'judensau', 'schwuchtel', 'nigger', 'parkplatzsex', 'outdoorsex', 'siegheil', 'heilhitler'],
  // Kontaktwege: keine Kontaktanbahnung über die öffentliche Karte
  kontakt: ['whatsapp', 'telegram', 'snapchat', 'instagram', 'threema', 'signal-nummer', 'tinder', 'joyclub']
};
function wfNorm(s) {
  return String(s || '').toLowerCase()
    .replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/ß/g, 'ss')
    .normalize('NFKD').replace(/[̀-ͯ]/g, '')
    .replace(/[0134578@$!|]/g, c => ({ 0: 'o', 1: 'i', 3: 'e', 4: 'a', 5: 's', 7: 't', 8: 'b', '@': 'a', $: 's', '!': 'i', '|': 'i' }[c]));
}
function gsWortfilter(text) {
  const roh = String(text || '');
  if (/[^\s@]+@[^\s@]+\.[a-z]{2,}/i.test(roh)) return { art: 'kontakt', treffer: 'E-Mail-Adresse' };
  if (/(https?:\/\/|www\.)\S+|\b[a-z0-9-]{2,}\.(de|com|net|org|io|me|info|eu|app|link|ly)\b/i.test(roh)) return { art: 'kontakt', treffer: 'Link' };
  const ohneDaten = roh.replace(/\b\d{1,2}\.\d{1,2}\.(\d{2,4})?/g, ' ').replace(/\b(19|20)\d\d\b/g, ' '); // Datumsangaben und Jahreszahlen sind keine Telefonnummern
  const ziffern = (ohneDaten.match(/\+?\d[\d\s/().-]{6,}\d/g) || []).some(t => t.replace(/\D/g, '').length >= 8);
  if (ziffern) return { art: 'kontakt', treffer: 'Telefonnummer' };
  const n = wfNorm(roh), woerter = n.split(/[^a-z-]+/).filter(Boolean).flatMap(w => [w, ...w.split('-')]), kompakt = n.replace(/[^a-z]/g, '');
  for (const w of woerter) {
    if (WF.kontakt.includes(w)) return { art: 'kontakt', treffer: w };
    if (WF.wort.includes(w)) return { art: 'wort', treffer: w };
    const a = WF.anfang.find(x => w.startsWith(x)); if (a) return { art: 'wort', treffer: a };
  }
  const u = WF.ueberall.find(x => kompakt.includes(x)); if (u) return { art: 'wort', treffer: u };
  return null;
}
/* WORTFILTER-END */
module.exports = { gsWortfilter, wfNorm, WF };
