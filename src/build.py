import re, sys, json, base64, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE)
sys.path.insert(0, os.path.join(HERE, 'gen') if os.path.isdir(os.path.join(HERE, 'gen')) else '/home/claude/gen')
# three.js r128 and manifold-3d 3.5.5: from node_modules if installed, else the copies already in the repo root.
def vendor(name, nm):
    for p in [nm, os.path.join(HERE, '..', name)]:
        if os.path.exists(p): return p
    raise SystemExit('missing ' + name)
from tools import GLYPH
from ui import AICON, MARK

def cssify(svg):
    def tag(m):
        t = m.group(0)
        styles = []
        def attr(a):
            styles.append(f'{a.group(1)}:var(--{a.group(2)})')
            return ''
        t2 = re.sub(r'\s(fill|stroke)="\{\{(\w+)\}\}"', attr, t)
        if styles:
            t2 = t2.replace('<', '<', 1)
            # insert style after tag name
            t2 = re.sub(r'^<(\w+)', lambda n: f'<{n.group(1)} style="{";".join(styles)}"', t2)
        return t2
    return re.sub(r'<[^>]+>', tag, svg)

glyph = {k: cssify(v) for k, v in GLYPH.items()}
flat = {k: f'<svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">{cssify(v)}</svg>' for k, v in AICON.items()}
LINE_P = {
 "back": '<path d="M14 5l-7 7 7 7"/>',
 "undo": '<path d="M9 7L5 11l4 4"/><path d="M5 11h9a5 5 0 010 10h-2"/>',
 "redo": '<path d="M15 7l4 4-4 4"/><path d="M19 11h-9a5 5 0 000 10h2"/>',
 "settings": '<path d="M5 7h14M5 12h14M5 17h14"/><circle cx="9" cy="7" r="1.8"/><circle cx="15" cy="12" r="1.8"/><circle cx="8" cy="17" r="1.8"/>',
 "plan": '<rect x="4" y="4" width="16" height="16" rx="1.5"/><path d="M4 12h9v8M13 4v4"/>',
 "image": '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.6"/><path d="M4 17l5-4.5 4 3.5 3-2.5 4.5 3.5"/>',
 "frame": '<path d="M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4"/><path d="M8 15c2-4 5-6 8-6"/>',
 "file": '<path d="M7 3.5h7l4 4V20a.5.5 0 01-.5.5h-10.5a.5.5 0 01-.5-.5V4a.5.5 0 01.5-.5z"/><path d="M14 3.5V8h4"/>',
 "down": '<path d="M6 9l6 6 6-6"/>',
 "up": '<path d="M6 15l6-6 6 6"/>',
 "eye": '<path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.5"/>',
 "folder": '<path d="M3.5 18V6.5A1.5 1.5 0 015 5h4l2 2.5h8A1.5 1.5 0 0120.5 9v9a1.5 1.5 0 01-1.5 1.5H5A1.5 1.5 0 013.5 18z"/>',
 "eyeOff": '<path d="M2.5 12s3.5-6 9.5-6c1.6 0 3 .4 4.2 1M21.5 12s-3.5 6-9.5 6c-1.6 0-3-.4-4.2-1"/><path d="M4 20L20 4"/>',
 "more": '<circle cx="6" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="18" cy="12" r="1.3"/>',
 "plus": '<path d="M12 5v14M5 12h14"/>',
 "pencil": '<path d="M5 19l1-4L16 5l3 3L9 18z"/><path d="M14 7l3 3"/>',
 "copy": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 00-1-1H5a1 1 0 00-1 1v10a1 1 0 001 1h3"/>',
 "filter": '<path d="M4 6h16M7 12h10M10 18h4"/>',
 "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
 "cube": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>',
 "pdf": '<path d="M3.5 5.5h17v13h-17zM12 5.5v8.5M3.5 14h17M6 11V8.5l2-1 2 1V11M15 17h3.5"/>',
 "cad": '<path d="M4 20V9.5L10 6v4.5L20 5v11.5L14 20z"/><path d="M10 10.5L4 14M14 20v-6.5L20 10M14 13.5l-4-3"/>',
 "trash": '<path d="M4.5 7h15M10 7V4.5h4V7M6.5 7l1 13h9l1-13"/>',
}
def line(k, size=22):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{LINE_P[k]}</svg>')
LINE = {k: line(k, 18 if k in ('down','up','eye','eyeOff','more','filter','check') else 22) for k in LINE_P}
gi = lambda inner: f'<svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">{inner}</svg>'
GUIDE_IC = {
 "ruler": gi('<rect x="3" y="14" width="34" height="12" rx="2" style="fill:var(--gBody)"/><path d="M7 14v4M11 14v2.5M15 14v4M19 14v2.5M23 14v4M27 14v2.5M31 14v4" style="stroke:var(--gTip)" stroke-width="1"/>'),
 "protractor": gi('<path d="M4 30a16 16 0 0132 0z" style="fill:var(--gBody)"/><path d="M12 30a8 8 0 0116 0" fill="none" style="stroke:var(--gTip)" stroke-width="1"/><circle cx="20" cy="30" r="1.6" style="fill:var(--gTip)"/>'),
 "setsquare": gi('<path d="M6 33H34V7Z" style="fill:var(--gBody);stroke:var(--gTip)" stroke-width="1.3" stroke-linejoin="round"/><path d="M14 29.5H30.5V17Z" style="fill:var(--bg)"/>'),
}
mark = MARK.replace('width="26" height="26"', 'width="26" height="26"')
icons = ('const GLYPH = ' + json.dumps(glyph) + ';\nconst FLAT = ' + json.dumps(flat) + ';\nconst LINE = ' + json.dumps(LINE) +
         ';\nconst GUIDE_IC = ' + json.dumps(GUIDE_IC) + ';\nconst MARK = ' + json.dumps(mark) + ';')
library = 'const LIFE = ' + open('gen/library.json').read() + ';'   # people and trees, drawn by gen/library.py
src = open('app.html').read().replace('/*ICONS*/', icons).replace('/*LIBRARY*/', library)

ati = 'data:image/png;base64,' + base64.b64encode(open('apple-touch-icon.png','rb').read()).decode()
GOOGLE = ('<link rel="preconnect" href="https://fonts.googleapis.com">\n'
          '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">')
single = src.replace('%TOUCHICON%', ati).replace('%MANIFEST%\n', '').replace('%FONT%', GOOGLE).replace('%COPY%', 'artifact')
import os
os.makedirs('dist/artifact', exist_ok=True); os.makedirs('dist/site', exist_ok=True)
open('dist/artifact/index.html','w').write(single)
site = src.replace('%TOUCHICON%', 'apple-touch-icon.png').replace('%MANIFEST%', '<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icon-192.png">').replace('%FONT%', '<style>\n' + open('fonts/inter.css').read() + '</style>').replace('%COPY%', 'site')
open('dist/site/index.html','w').write(site)
json.dump({"name":"Ideate","short_name":"Ideate","display":"standalone","orientation":"any","start_url":"./","scope":"./",
  "background_color":"#F6F4EF","theme_color":"#F6F4EF","icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png"}]},
  open('dist/site/manifest.webmanifest','w'))
import shutil
for f in ['apple-touch-icon.png','icon-192.png','icon-512.png']: shutil.copy(f, 'dist/site/'+f)
T3 = vendor('three.min.js', '/home/claude/three-lib/node_modules/three/build/three.min.js'); shutil.copy(T3, 'dist/site/three.min.js'); shutil.copy(T3, 'dist/artifact/three.min.js')
print(len(single))
for f in ['manifold.js', 'manifold.wasm']:
    for d in ['dist/site', 'dist/artifact']: shutil.copy(vendor(f, '/home/claude/manifold/node_modules/manifold-3d/' + f), d + '/' + f)
# pdf.js 4.10.38 (the legacy build, renamed .js), fetched only when a PDF is brought in.
for f in ['pdf.min.js', 'pdf.worker.min.js']:
    for d in ['dist/site', 'dist/artifact']: shutil.copy(vendor(f, ''), d + '/' + f)
# rhino3dm 9.2.0 (openNURBS, MIT licence; the module build, renamed), fetched only when a Rhino file is asked for.
for f in ['rhino3dm.js', 'rhino3dm.wasm']:
    for d in ['dist/site', 'dist/artifact']: shutil.copy(vendor(f, ''), d + '/' + f)
# The font, kept with the site so that it is there offline (the artifact still asks Google Fonts for it).
FONTS = sorted(f for f in os.listdir('fonts') if f.endswith('.woff2'))
for f in FONTS + ['OFL.txt']: shutil.copy('fonts/' + f, 'dist/site/' + f)
# sw.js keeps every file of the site on the iPad. A file left out of APP, or whose hash is wrong, breaks opening offline.
APP = ['index.html', 'manifest.webmanifest', 'apple-touch-icon.png', 'icon-192.png', 'icon-512.png', 'three.min.js', 'manifold.js', 'manifold.wasm',
       'pdf.min.js', 'pdf.worker.min.js', 'rhino3dm.js', 'rhino3dm.wasm'] + FONTS
files = {f: hashlib.sha256(open('dist/site/' + f, 'rb').read()).hexdigest()[:16] for f in APP}
open('dist/site/sw.js', 'w').write(open('sw.js').read().replace('{/*FILES*/}', json.dumps(files, indent=1)))
# --release: the whole site into the repo root, which is what GitHub Pages serves. index.html must never go without sw.js:
# an iPad that has Ideate stored learns of a new version only from sw.js.
if '--release' in sys.argv:
    for f in APP + ['sw.js', 'OFL.txt']: shutil.copy('dist/site/' + f, '../' + f)
    print('copied to the repo root')
