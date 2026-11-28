"""Local-only target for manual k6 experiments; no production access."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from time import sleep
from urllib.parse import parse_qs, urlsplit

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = parse_qs(urlsplit(self.path).query)
        if query.get("mode") == ["slow"]:
            sleep(.2)
        status = 503 if query.get("mode") == ["failure"] else 200
        self.send_response(status)
        self.end_headers()
        self.wfile.write(b"synthetic")

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
