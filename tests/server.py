# Local test server: the app under /app/, mock streams (redirects, HLS, radio mp3) elsewhere, ~120ms per request like a CDN.
import http.server, time, os
HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.join(HERE,'srv'); APP=os.environ.get('APP_DIR', os.path.join(HERE,'..','www'))
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, p):
        p=p.split('?')[0]
        if p.startswith('/app/'): return APP+p[4:]
        return ROOT+p
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin','*'); self.send_header('Cache-Control','max-age=60' if self.path.endswith(('.m4s','.mp4')) else 'no-cache'); super().end_headers()
    def do_GET(self):
        if not self.path.startswith('/app/'): time.sleep(0.12)
        if self.path.startswith('/redir/'):
            self.send_response(302); self.send_header('Location','/'+self.path[7:]); self.end_headers(); return
        super().do_GET()
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8099),H).serve_forever()
