"""Récepteur de démonstration local : aucun message externe n'est envoyé."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json

target=Path('/data/notifications.jsonl')
target.parent.mkdir(parents=True,exist_ok=True)
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path!='/alerts':self.send_error(404);return
        count=int(self.headers.get('Content-Length','0'))
        if count>1024*1024:self.send_error(413);return
        payload=json.loads(self.rfile.read(count))
        with target.open('a') as f:f.write(json.dumps(payload)+'\n')
        self.send_response(204);self.end_headers()
    def do_GET(self):
        data=[json.loads(line) for line in target.read_text().splitlines()] if target.exists() else []
        body=json.dumps(data).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(body)
HTTPServer(('0.0.0.0',8085),Handler).serve_forever()
