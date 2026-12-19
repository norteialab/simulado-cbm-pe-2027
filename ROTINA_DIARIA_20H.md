# Rotina de Distribuição & Comunidade — Referência Consolidada

> **AVISO DE UNIFICAÇÃO (19/12/2026):** As rotinas antigas via cron de navegador (12h30 e 20h) foram **desativadas** para eliminar queima de cota. A distribuição oficial agora segue exclusivamente **[docs/playbooks/distribuicao.md](docs/playbooks/distribuicao.md)** e **[logs/fila.md](logs/fila.md)**, operados em conjunto com **Codex CLI + Metricool**.

---

## Regras Permanentes de Segurança e Comunidade (Válidas em Todos os Canais)

- **Zero automação agressiva / anti-bloqueio:** parar imediatamente diante de qualquer CAPTCHA, verificação humana ou mensagem de erro da plataforma.
- **Sigilo absoluto:** nunca mencionar vínculo profissional, corporação, patente ou dados pessoais.
- **Sem link em comentários:** links com UTM (`?utm_source=REDE`) vão apenas na bio, descrição (YouTube/Facebook/Pinterest) ou envio direto quando solicitado.
- **DM em 2 etapas:** nunca enviar link na primeira mensagem; oferecer ajuda primeiro e só mandar o link após resposta positiva.
- **Reddit (`r/concursospublicos`, `r/estudosBR`, `r/Recife`, `r/Pernambuco`, `r/concursos`):** fase de aquecimento com **zero link**, apenas respostas úteis e humanas para ganhar Comment Karma.
- **Telegram (grupos abertos):** participação natural tirando dúvidas reais; zero DM fria.
- **Cadência:** intervalo mínimo de **2h–4h** entre publicações, priorizando o formato campeão **Desafio 5s AOCP**.

## Monitoramento de Edital (0 Tokens)
- O Radar da banca roda via `automacoes/monitor_aocp_free.py` (3x/dia no `crontab`: `09h, 14h, 19h`) sem consumo de IA, enviando alerta no Telegram somente quando surge atualização nova.
