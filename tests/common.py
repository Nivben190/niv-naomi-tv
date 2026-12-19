"""Shared by all tests. ENGINE=chromium (default) or webkit (Safari's engine, as on iPhone/iPad)."""
import os
ENGINE = os.environ.get('ENGINE', 'chromium')
APP_DIR = os.environ.get('APP_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'www'))
async def launch(p):
    if ENGINE == 'webkit':
        return await p.webkit.launch()
    return await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
