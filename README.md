# Experian Strategy AI — simulador local

## Requisitos
Python 3.9+ e navegador moderno. Não requer dependências externas para o modo determinístico.

## Executar
- Windows: duplo clique em `INICIAR_WINDOWS.bat`.
- macOS/Linux: `chmod +x INICIAR_MAC_LINUX.sh && ./INICIAR_MAC_LINUX.sh`.
- Manual: `python server.py` e abrir http://127.0.0.1:8000.

## O que funciona
- Quatro ferramentas server-side determinísticas e allowlisted.
- Priorização operacional (não chance individual de pagamento).
- Cenário matemático reconciliado: R$58.600 prioritários + R$5.700 outros = R$64.300; 80% de regularização hipotética e desconto 10% resultam em R$42.192 líquidos simulados.
- Preview de mensagens, seleção individual, aprovação demonstrativa e JSON das tools.
- Consulta pública BCB SGS 432 (Meta Selic) como contexto macroeconômico, com fallback.
- LLM opcional por `OPENAI_API_KEY` no backend; sem a chave, modo determinístico.

## Limites
Dados sintéticos. Aprovação só gera log local. Nenhum e-mail/WhatsApp é enviado, nenhum pagamento é feito e nenhum ERP é alterado. Não é produto de produção nem aconselhamento financeiro.

## Testes
`python -m unittest discover -s tests -v`

## Vercel
Defina Root Directory como `simulador_local`. Funções Python em `api/`. Configure `OPENAI_API_KEY` apenas se for demonstrar LLM e mantenha-a em Environment Variables.
