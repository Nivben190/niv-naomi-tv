#!/usr/bin/env python3
"""Builds www/bundle.html (app.html with style.css + app.js inlined) and www/version.json.
Run before packaging/publishing. Version = build time in seconds, so newer builds always win."""
import json, os, sys, time
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'www')
v = int(sys.argv[1]) if len(sys.argv) > 1 else int(time.time())
html = open(os.path.join(root, 'app.html'), encoding='utf-8').read()
css = open(os.path.join(root, 'style.css'), encoding='utf-8').read()
js = open(os.path.join(root, 'app.js'), encoding='utf-8').read()
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>\n' + css + '\n</style>')
html = html.replace('<script src="app.js"></script>', '<script>\n' + js.replace('</script', '<\\/script') + '\n</script>')
html = html.replace('__APP_V__', str(v))
# the number people see: VERSION file (1.0.0, 1.0.1, …); the build time above only decides which copy is newer
ver = open(os.path.join(root, '..', 'VERSION')).read().strip()
html = html.replace('__APP_VER__', ver)
assert '<!--live-tv-app-->' in html and 'href="style.css"' not in html and 'src="app.js"' not in html
open(os.path.join(root, 'bundle.html'), 'w', encoding='utf-8').write(html)
json.dump({'v': v, 'ver': ver}, open(os.path.join(root, 'version.json'), 'w'))
print('bundle.html v%d, %d bytes' % (v, len(html)))
