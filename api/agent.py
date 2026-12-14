from http.server import BaseHTTPRequestHandler
import json
from server import run_agent

class handler(BaseHTTPRequestHandler):
    def _json(self, payload, status=200):
        body=json.dumps(payload,ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Allow","POST, OPTIONS")
        self.end_headers()

    def do_POST(self):
        try:
            size=int(self.headers.get("Content-Length","0"))
            if size<=0 or size>20000: return self._json({"error":"payload_size_invalid"},413)
            body=json.loads(self.rfile.read(size).decode("utf-8"))
            prompt=str(body.get("message","")).strip()
            if not prompt: return self._json({"error":"message_required"},400)
            if len(prompt)>3000: return self._json({"error":"message_too_long"},400)
            return self._json(run_agent(prompt))
        except Exception:
            return self._json({"error":"agent_execution_failed","message":"Não foi possível concluir a solicitação. Tente novamente."},502)
