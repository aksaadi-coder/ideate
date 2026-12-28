# Ideate

A sketching app for iPad: draw with Apple Pencil, snap strokes into clean shapes, work in layers, and pull shapes up into 3D massing.

Open it at https://aksaadi-coder.github.io/ideate/ in Safari on iPad, then Share › Add to Home Screen.

After it has been opened once from the Home Screen with internet, it opens and works without. Settings › About says when it is ready, and new versions arrive by themselves the next time there is internet.

Drawings are kept inside the app on the iPad (IndexedDB). Nothing you draw is stored in this repository.

To release: change `src/app.html`, then `python3 src/build.py --release`. It copies the whole site to the root, with `sw.js`, which is how a stored copy learns that there is a new version. Never copy `index.html` alone.
