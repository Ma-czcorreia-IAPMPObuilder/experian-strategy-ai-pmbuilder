#!/usr/bin/env python3
"""Experian Strategy AI — servidor local de demonstração.
Ferramentas financeiras determinísticas; LLM opcional via OPENAI_API_KEY no servidor.
"""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from pathlib import Path
import json, os, datetime

ROOT = Path(__file__).resolve().parent
PORT = int(os.getenv("PORT", "8000"))
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

def load_portfolio():
    # Cinco recebíveis prioritários (R$ 58.600) + outros títulos (R$ 5.700)
    # fecham a exposição vencida sintética em R$ 64.300.
    return [
        {"id":"R-001","client":"Alfa Distribuidora","amount":24500.0,"days_overdue":28,"due":"2026-12-01"},
        {"id":"R-002","client":"Beta Comércio","amount":12300.0,"days_overdue":18,"due":"2026-12-11"},
        {"id":"R-003","client":"Gama Materiais","amount":8700.0,"days_overdue":21,"due":"2026-12-08"},
        {"id":"R-004","client":"Delta Serviços","amount":7200.0,"days_overdue":15,"due":"2026-12-14"},
        {"id":"R-005","client":"Épsilon Atacado","amount":5900.0,"days_overdue":12,"due":"2026-12-17"},
    ]

OTHER_OVERDUE_BRL = 5700.0

def rank_receivables(max_items=5):
    rows = load_portfolio()
    # Priority is a transparent operational heuristic, not a default probability of payment.
    for r in rows:
        r["priority_score"] = round(min(100, r["days_overdue"] * 1.5 + (r["amount"]/1000) * 0.8), 1)
        r["reason"] = f'{r["days_overdue"]} dias em atraso; exposição de R$ {r["amount"]:,.2f}'
    return sorted(rows, key=lambda x:(-x["priority_score"],-x["amount"]))[:max(1,min(int(max_items),5))]

def simulate_cash_impact(horizon_days=15, recovery_rate=0.80, discount_rate=0.10):
    prioritized = sum(r["amount"] for r in rank_receivables(5))
    overdue_total = prioritized + OTHER_OVERDUE_BRL
    recovery = max(0.0, min(float(recovery_rate), 1.0))
    discount = max(0.0, min(float(discount_rate), 0.10))
    gross_scenario = round(prioritized * recovery, 2)
    concession = round(gross_scenario * discount, 2)
    net_scenario = round(gross_scenario - concession, 2)
    return {"horizon_days":int(horizon_days),"overdue_exposure_brl":round(overdue_total,2),
            "prioritized_receivables_brl":round(prioritized,2),"other_overdue_receivables_brl":OTHER_OVERDUE_BRL,
            "assumed_recovery_rate":recovery,"assumed_discount_rate":discount,
            "gross_scenario_brl":gross_scenario,"discount_concession_brl":concession,
            "net_scenario_brl":net_scenario,
            "formula":"(recebíveis prioritários × hipótese de regularização) × (1 − desconto hipotético)",
            "warning":"Cenário hipotético com premissas editáveis; não é previsão, score nem probabilidade individual."}

def draft_collection_action(receivable_id="R-001", tone="respeitoso", channel="e-mail"):
    item = next((r for r in load_portfolio() if r["id"]==receivable_id), load_portfolio()[0])
    return {"receivable_id":item["id"],"client":item["client"],"channel":channel,
            "draft":f"Olá, equipe {item['client']}. Identificamos um título em aberto e gostaríamos de confirmar se há alguma previsão de pagamento ou necessidade de apoio. Podemos conversar sobre as alternativas disponíveis?",
            "tone":tone,"requires_human_approval":True,"sent":False}

def create_followup_plan(receivable_ids=None, cadence_days=3):
    ids=receivable_ids or [r["id"] for r in rank_receivables(3)]
    return {"tasks":[{"receivable_id":rid,"action":"Revisar retorno e atualizar status","due_in_days":int(cadence_days)} for rid in ids],
            "created_externally":False,"requires_human_approval":True}

TOOLS = [
 {"type":"function","function":{"name":"rank_receivables","description":"Consulta e prioriza recebíveis sintéticos usando regra operacional explicável, sem probabilidade de pagamento.","parameters":{"type":"object","properties":{"max_items":{"type":"integer","minimum":1,"maximum":5}},"additionalProperties":False}}},
 {"type":"function","function":{"name":"simulate_cash_impact","description":"Calcula cenário financeiro determinístico com taxa hipotética de regularização e desconto limitado a 10%.","parameters":{"type":"object","properties":{"horizon_days":{"type":"integer","minimum":1,"maximum":90},"recovery_rate":{"type":"number","minimum":0,"maximum":1},"discount_rate":{"type":"number","minimum":0,"maximum":0.1}},"additionalProperties":False}}},
 {"type":"function","function":{"name":"draft_collection_action","description":"Prepara rascunho consultivo de cobrança; nunca envia.","parameters":{"type":"object","properties":{"receivable_id":{"type":"string","enum":["R-001","R-002","R-003","R-004","R-005"]},"tone":{"type":"string","enum":["respeitoso","objetivo","consultivo"]},"channel":{"type":"string","enum":["e-mail","WhatsApp","telefone"]}},"additionalProperties":False}}},
 {"type":"function","function":{"name":"create_followup_plan","description":"Prepara tarefas locais de acompanhamento; não cria tarefas externas.","parameters":{"type":"object","properties":{"receivable_ids":{"type":"array","items":{"type":"string","enum":["R-001","R-002","R-003","R-004","R-005"]},"maxItems":5},"cadence_days":{"type":"integer","minimum":1,"maximum":30}},"additionalProperties":False}}}
]
def execute_tool(name,args):
    if not isinstance(args,dict): raise ValueError("Argumentos inválidos")
    schemas={
      "rank_receivables":{"max_items"},
      "simulate_cash_impact":{"horizon_days","recovery_rate","discount_rate"},
      "draft_collection_action":{"receivable_id","tone","channel"},
      "create_followup_plan":{"receivable_ids","cadence_days"}
    }
    if name not in schemas: raise ValueError("Ferramenta não permitida")
    if set(args)-schemas[name]: raise ValueError("Argumento não permitido")
    if name=="rank_receivables":
        value=args.get("max_items",5)
        if isinstance(value,bool) or not isinstance(value,int) or not 1<=value<=5: raise ValueError("max_items fora do limite")
        return rank_receivables(**args)
    if name=="simulate_cash_impact":
        days=args.get("horizon_days",15); recovery=args.get("recovery_rate",0.80); discount=args.get("discount_rate",0.10)
        if isinstance(days,bool) or not isinstance(days,int) or not 1<=days<=90: raise ValueError("horizon_days fora do limite")
        if isinstance(recovery,bool) or not isinstance(recovery,(int,float)) or not 0<=recovery<=1: raise ValueError("recovery_rate fora do limite")
        if isinstance(discount,bool) or not isinstance(discount,(int,float)) or not 0<=discount<=0.10: raise ValueError("discount_rate fora do limite")
        return simulate_cash_impact(**args)
    if name=="draft_collection_action":
        if args.get("receivable_id","R-001") not in [r["id"] for r in load_portfolio()]: raise ValueError("Recebível não permitido")
        if args.get("tone","respeitoso") not in ["respeitoso","objetivo","consultivo"]: raise ValueError("Tom não permitido")
        if args.get("channel","e-mail") not in ["e-mail","WhatsApp","telefone"]: raise ValueError("Canal não permitido")
        return draft_collection_action(**args)
    if name=="create_followup_plan":
        ids=args.get("receivable_ids")
        if ids is not None and (not isinstance(ids,list) or len(ids)>5 or any(x not in [r["id"] for r in load_portfolio()] for x in ids)): raise ValueError("Lista de recebíveis inválida")
        cadence=args.get("cadence_days",3)
        if isinstance(cadence,bool) or not isinstance(cadence,int) or not 1<=cadence<=30: raise ValueError("cadence_days fora do limite")
        return create_followup_plan(**args)

def run_agent(user_text):
    key=os.getenv("OPENAI_API_KEY")
    if not key:
        # Honest local mode: real server-side tool execution, deterministic planner.
        results={
          "rank_receivables":rank_receivables(5),
          "simulate_cash_impact":simulate_cash_impact(15,0.80,0.10),
          "draft_collection_action":draft_collection_action("R-001","respeitoso","e-mail"),
          "create_followup_plan":create_followup_plan()
        }
        return {"mode":"deterministic-demo","assistant":"Analisei a carteira sintética e executei as quatro ferramentas locais. A exposição vencida da amostra é R$ 64.300. No cenário hipotético de regularização de 80% dos cinco prioritários com desconto de 10%, o valor líquido simulado é R$ 42.192 em 15 dias. Isso não é previsão nem probabilidade de pagamento. Preparei um rascunho e tarefas; nada foi enviado ou criado fora desta sessão. Revise tudo antes de qualquer uso real.",
                "tool_results":results,"tool_calls":list(results.keys())}
    messages=[
      {"role":"system","content":"Você é X (pronuncia-se Éks), copiloto de caixa e recebíveis para PMEs. Responda em pt-BR. Use ferramentas quando necessário. Valores financeiros devem vir das ferramentas determinísticas; nunca invente probabilidade de pagamento. Nunca afirme que enviou mensagem ou executou ação externa. Explique premissas e peça aprovação humana para ações."},
      {"role":"user","content":user_text}
    ]
    tool_results={}
    for _ in range(3):
        payload={"model":MODEL,"messages":messages,"tools":TOOLS,"tool_choice":"auto","temperature":0.2}
        req=Request("https://api.openai.com/v1/chat/completions",data=json.dumps(payload).encode(),
                    headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
        with urlopen(req,timeout=15) as resp: data=json.loads(resp.read().decode())
        msg=data["choices"][0]["message"]; messages.append(msg)
        calls=msg.get("tool_calls") or []
        if not calls: return {"mode":"llm-tool-calling","assistant":msg.get("content") or "Concluído.","tool_results":tool_results,"tool_calls":list(tool_results)}
        for call in calls:
            name=call["function"]["name"]; args=json.loads(call["function"].get("arguments") or "{}")
            result=execute_tool(name,args); tool_results[name]=result
            messages.append({"role":"tool","tool_call_id":call["id"],"content":json.dumps(result,ensure_ascii=False)})
    return {"mode":"llm-tool-calling","assistant":"Executei o limite de ferramentas desta rodada. Revise os resultados antes de aprovar qualquer ação.","tool_results":tool_results,"tool_calls":list(tool_results)}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(ROOT),**kwargs)
    def do_GET(self):
        if self.path=="/api/health":
            return self.send_json({"status":"ok","mode":"local-demo","llm_configured":bool(os.getenv("OPENAI_API_KEY")),"external_actions":False})
        if self.path=="/api/selic":
            url="https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
            try:
                req=Request(url,headers={"User-Agent":"ExperianStrategyAI-Demo/2.0"})
                with urlopen(req,timeout=8) as resp: data=json.loads(resp.read().decode())
                item=data[-1] if data else {}
                return self.send_json({"source":"Banco Central do Brasil — SGS 432","date":item.get("data"),"value":item.get("valor"),"use":"contexto macroeconômico; não determina score ou probabilidade de pagamento"})
            except Exception:
                return self.send_json({"source":"Banco Central do Brasil — SGS 432","available":False,"message":"API pública indisponível; fallback local."})
        return super().do_GET()
    def do_POST(self):
        if self.path!="/api/agent": return self.send_json({"error":"not_found"},404)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if size>20000: return self.send_json({"error":"payload_too_large"},413)
            body=json.loads(self.rfile.read(size).decode("utf-8"))
            prompt=str(body.get("message","")).strip()
            if not prompt: return self.send_json({"error":"message_required"},400)
            if len(prompt)>3000: return self.send_json({"error":"message_too_long"},400)
            return self.send_json(run_agent(prompt))
        except HTTPError as e:
            return self.send_json({"error":"llm_provider_error","detail":str(e.code)},502)
        except Exception as e:
            return self.send_json({"error":"agent_error","detail":str(e)},500)
    def send_json(self,obj,status=200):
        payload=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin","http://127.0.0.1:"+str(PORT))
        self.send_header("Content-Length",str(len(payload))); self.end_headers(); self.wfile.write(payload)
    def log_message(self,fmt,*args): print("[local]",fmt%args)
if __name__=="__main__":
    os.chdir(ROOT)
    print(f"Experian Strategy AI local: http://127.0.0.1:{PORT}")
    print("LLM:", "OpenAI tool calling configurado" if os.getenv("OPENAI_API_KEY") else "modo determinístico local (configure OPENAI_API_KEY para LLM)")
    ThreadingHTTPServer(("127.0.0.1",PORT),Handler).serve_forever()
