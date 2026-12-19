# Playbook: Site, Fila e Automação

- Editar apenas o arquivo estritamente necessário no repositório; **nunca varrer pastas inteiras**.
- **Delegação ao Codex CLI (`codex exec`):** usar `codex exec -C <repo> --dangerously-bypass-approvals-and-sandbox --ephemeral` (AppArmor do Linux bloqueia bubblewrap) para código pesado (`site/`, sync `site/` → `docs/`, FFmpeg, scripts locais) e despacho de itens `PRONTO_CODEX` da fila; não alterar `automacoes/` sem aprovação da CEO.
- **Radar AOCP (0 tokens):** `automacoes/monitor_aocp_free.py` roda no `crontab` (09h, 14h, 19h) via RSS público e alerta no Telegram somente quando há novidade.
- Manter `logs/fila.md` em **1 linha por item**: `[DATA] | [TEMA] | [STATUS] | [REDE]`.
- Trabalhar em lotes de **1 a 3 temas**, indicar o modelo por etapa (`flash_lite`/`flash`/`pro`) e sinalizar `/compact` ao fim de cada lote.
- **Sigilo:** nunca mencionar vínculo profissional, corporação ou patente em arquivos, prompts ou commits.
