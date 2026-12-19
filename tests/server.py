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
        if '/live.livx/' in self.path:          # a live stream that keeps up to 12 hours (like the real Israeli streams)
            import urllib.parse as up, math
            q=up.parse_qs(up.urlparse(self.path).query); dvr=int(q.get('dvr',['0'])[0] or 0)
            if self.path.split('?')[0].endswith('playlist.m3u8'):
                body='#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=2000000,RESOLUTION=1280x720\nindex.m3u8'+(('?dvr=%d'%dvr) if dvr else '')+'\n'
            else:
                n=int(time.time()//2); cnt=min(21600, max(6, dvr//2000)) if dvr else 6; first=n-cnt+1
                L=['#EXTM3U','#EXT-X-VERSION:7','#EXT-X-TARGETDURATION:2','#EXT-X-MEDIA-SEQUENCE:%d'%first,'#EXT-X-DISCONTINUITY-SEQUENCE:%d'%(first//15),'#EXT-X-MAP:URI="/ch1/init.mp4"']
                for sq in range(first,n+1):
                    if sq%15==0 and sq!=first: L.append('#EXT-X-DISCONTINUITY')
                    L+=['#EXTINF:2.000000,','/ch1/index%d.m4s'%(sq%15)]
                body='\n'.join(L)+'\n'
            b=body.encode(); self.send_response(200); self.send_header('Content-Type','application/vnd.apple.mpegurl'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
        if '/Manifest.ism/' in self.path:        # a 2-minute on-demand programme (like Kan's archive)
            if self.path.split('?')[0].endswith('playlist.m3u8'):
                body='#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=2000000,RESOLUTION=1280x720\nindex.m3u8\n'
            else:
                L=['#EXTM3U','#EXT-X-VERSION:7','#EXT-X-TARGETDURATION:2','#EXT-X-PLAYLIST-TYPE:VOD','#EXT-X-MEDIA-SEQUENCE:0','#EXT-X-MAP:URI="/ch1/init.mp4"']
                for sq in range(60):
                    if sq%15==0 and sq: L.append('#EXT-X-DISCONTINUITY')
                    L+=['#EXTINF:2.000000,','/ch1/index%d.m4s'%(sq%15)]
                body='\n'.join(L)+'\n#EXT-X-ENDLIST\n'
            b=body.encode(); self.send_response(200); self.send_header('Content-Type','application/vnd.apple.mpegurl'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith('/redir/'):
            self.send_response(302); self.send_header('Location','/'+self.path[7:]); self.end_headers(); return
        super().do_GET()
    def log_message(self,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8099),H).serve_forever()
