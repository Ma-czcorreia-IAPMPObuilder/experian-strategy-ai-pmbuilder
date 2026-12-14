from http.server import BaseHTTPRequestHandler
import json, os
class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body=json.dumps({"status":"ok","mode":"vercel-serverless","llm_configured":bool(os.getenv("OPENAI_API_KEY")),"external_actions":False}).encode()
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
