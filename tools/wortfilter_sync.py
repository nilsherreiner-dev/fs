# Kopiert den Wortfilter (functions/wortfilter.js, Block WORTFILTER-START … WORTFILTER-END) nach index.html.
# Aufruf im Repo-Ordner: python3 tools/wortfilter_sync.py   (mit --check nur prüfen)
import sys, re
q = open('functions/wortfilter.js', encoding='utf-8').read()
a, e = '/* WORTFILTER-START */', '/* WORTFILTER-END */'
block = q[q.index(a):q.index(e) + len(e)]
s = open('index.html', encoding='utf-8').read()
alt = s[s.index(a):s.index(e) + len(e)]
if '--check' in sys.argv:
    print('gleich' if alt == block else 'UNTERSCHIEDLICH'); sys.exit(0 if alt == block else 1)
open('index.html', 'w', encoding='utf-8').write(s.replace(alt, block))
print('kopiert')
