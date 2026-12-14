from http.server import BaseHTTPRequestHandler
from urllib.request import Request, urlopen
import json

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url="https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
        try:
            req=Request(url,headers={"User-Agent":"ExperianStrategyAI/1.0"})
            with urlopen(req,timeout=8) as resp: data=json.loads(resp.read().decode("utf-8"))
            item=data[-1] if data else {}
            result={"source":"Banco Central do Brasil — SGS 432","date":item.get("data"),"value":item.get("valor"),"use":"contexto macroeconômico; não determina score ou probabilidade de pagamento","available":bool(item)}
            status=200 if item else 503
        except Exception:
            result={"source":"Banco Central do Brasil — SGS 432","available":False,"message":"API pública indisponível; fallback local."}
            status=200
        body=json.dumps(result,ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Cache-Control","public, max-age=900")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
