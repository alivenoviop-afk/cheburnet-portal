import json, webbrowser, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from ddgs import DDGS
import requests

root = Path(__file__).parent
home = 'http://127.0.0.1:8787/'

class Portal(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200 if self.path == '/' else 404)
        self.end_headers()

    def do_GET(self):
        path = urlsplit(self.path)
        if not os.getenv('RENDER') and self.headers.get('Host') != '127.0.0.1:8787':
            return self.send_error(403)
        if path.path == '/warning.mp3':
            data = (root / 'warning.mp3').read_bytes()
            mime = 'audio/mpeg'
        elif path.path in ('/', '/dj.jpg', '/4756.jpg', '/5723.jpg', '/portrait.jpg', '/poster0.jpg', '/poster1.jpg', '/poster2.jpg'):
            if not (root / (path.path[1:] or 'index.html')).is_file():
                return self.send_error(404)
            data = (root / (path.path[1:] or 'index.html')).read_bytes()
            mime = 'text/html; charset=utf-8' if path.path == '/' else 'image/jpeg'
        elif path.path in ('/search','/weather'):
            mime = 'application/json'
            try:
                if path.path == '/weather':
                    result = requests.get('https://api.open-meteo.com/v1/forecast?latitude=52.72&longitude=41.45&current=temperature_2m,wind_speed_10m&wind_speed_unit=ms',timeout=6).json()['current']
                else:
                    q = parse_qs(path.query)['q'][0].strip()[:200]
                    rows = DDGS(timeout=7).text(q,region='ru-ru',max_results=18)
                    result = [dict(title=r['title'],url=r['href'],body=r.get('body','')[:300])
                              for r in rows if r['href'].startswith(('https://','http://'))][:12]
                data = json.dumps(result).encode()
            except Exception:
                return self.send_error(502)
        else:
            data = (root / '404.html').read_bytes()
            mime = 'text/html; charset=utf-8'
        self.send_response(404 if path.path != '/' and mime.startswith('text/html') else 200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Referrer-Policy','no-referrer')
        self.end_headers()
        self.wfile.write(data)

if __name__ == '__main__':
    if os.getenv('RENDER'):
        ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','10000'))), Portal).serve_forever()
        raise SystemExit
    try:
        server = ThreadingHTTPServer(('127.0.0.1',8787), Portal)
    except OSError as error:
        if error.winerror != 10048:
            raise
        webbrowser.open(home)
        raise SystemExit
    print(home)
    webbrowser.open(home)
    server.serve_forever()
