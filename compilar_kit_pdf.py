#!/usr/bin/env python3
"""
Compilador Editorial do Produto Kiwify — Kit Completo Reta Final CBM PE 2027 (Estilo AOCP)
Valida rigorosamente as 120 questões (2 simulados completos de 60q no peso exato do edital),
gera HTML editorial com paginação limpa e renderiza o PDF final via Google Chrome headless.
"""

from __future__ import annotations
import html
import json
import re
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PARTES_DIR = BASE_DIR / "produto_kiwify" / "partes"
OUT_DIR = BASE_DIR / "produto_kiwify"
HTML_FILE = OUT_DIR / "kit_cbm_pe_2027.html"
PDF_FILE = OUT_DIR / "Kit_Completo_CBM_PE_2027_AOCP.pdf"
JSON_CONSOLIDADO = OUT_DIR / "banco_120_questoes.json"

ORDEM_DISCIPLINAS = [
    ("Bloco I", "Língua Portuguesa", 10),
    ("Bloco I", "Matemática", 10),
    ("Bloco I", "Informática", 5),
    ("Bloco I", "Raciocínio Lógico", 5),
    ("Bloco II", "Física", 5),
    ("Bloco II", "Biologia", 5),
    ("Bloco III", "Direito Constitucional", 10),
    ("Bloco III", "Atualidades", 5),
    ("Bloco III", "História de Pernambuco", 5),
]
LETRAS = ["A", "B", "C", "D", "E"]


def esc(s: str) -> str:
    return html.escape(str(s or ""))


def validar_e_organizar() -> tuple[list[dict], list[dict], dict]:
    b1 = json.loads((PARTES_DIR / "bloco1_60q.json").read_text(encoding="utf-8"))
    b2 = json.loads((PARTES_DIR / "bloco2_20q.json").read_text(encoding="utf-8"))
    b3 = json.loads((PARTES_DIR / "bloco3_40q.json").read_text(encoding="utf-8"))
    guia = json.loads((PARTES_DIR / "guia_resumo_redacao.json").read_text(encoding="utf-8"))

    todas = b1 + b2 + b3
    assert len(todas) == 120, f"Esperado 120 questões, encontrado {len(todas)}"

    # Validação individual de cada questão
    erros = []
    for i, q in enumerate(todas, 1):
        alts = q.get("alternativas", [])
        cor = q.get("correta")
        com = q.get("comentario", "")
        if len(alts) != 5:
            erros.append(f"Item {i} ({q.get('disciplina')}): {len(alts)} alternativas")
        if cor not in (0, 1, 2, 3, 4):
            erros.append(f"Item {i}: índice correta inválido ({cor})")
        else:
            m = re.search(r"Gabarito\s+([A-E])\b", com)
            if m and m.group(1) != LETRAS[cor]:
                erros.append(f"Item {i} ({q.get('disciplina')}): comentário diz {m.group(1)} mas índice é {LETRAS[cor]}")
    if erros:
        raise ValueError("Erros de QA encontrados:\n" + "\n".join(erros))

    def ordenar_simulado(num: int) -> list[dict]:
        itens = [q for q in todas if int(q.get("simulado", 0)) == num]
        ordenado = []
        for bloco, disc, esperado in ORDEM_DISCIPLINAS:
            grupo = [q for q in itens if q.get("disciplina") == disc]
            assert len(grupo) == esperado, f"Simulado {num} / {disc}: esperado {esperado}, achado {len(grupo)}"
            ordenado.extend(grupo)
        for idx, q in enumerate(ordenado, 1):
            q["numero_prova"] = idx
        return ordenado

    sim1 = ordenar_simulado(1)
    sim2 = ordenar_simulado(2)
    JSON_CONSOLIDADO.write_text(json.dumps({"simulado_1": sim1, "simulado_2": sim2}, ensure_ascii=False, indent=2), encoding="utf-8")
    return sim1, sim2, guia


def render_simulado_html(titulo: str, questoes: list[dict]) -> str:
    partes = [f'<section class="page-break"><div class="section-banner">{esc(titulo)}</div>']
    partes.append('<p class="intro-note">Estrutura oficial Soldado CBM PE (Instituto AOCP): 60 questões (Bloco I: 30 | Bloco II: 10 | Bloco III: 20). Critério eliminatório: mínimo de 30% em cada bloco e não zerar nenhuma disciplina.</p>')

    bloco_atual = ""
    disc_atual = ""
    for q in questoes:
        if q["bloco"] != bloco_atual:
            bloco_atual = q["bloco"]
            partes.append(f'<h2 class="bloco-title">{esc(bloco_atual)}</h2>')
        if q["disciplina"] != disc_atual:
            disc_atual = q["disciplina"]
            partes.append(f'<h3 class="disc-title">{esc(disc_atual)}</h3>')
        alts_html = "".join(f'<div class="alt">{esc(a)}</div>' for a in q["alternativas"])
        partes.append(
            f'<div class="q-card">'
            f'<div class="q-num">Questão {q["numero_prova"]:02d}</div>'
            f'<div class="q-enun">{esc(q["enunciado"])}</div>'
            f'<div class="q-alts">{alts_html}</div>'
            f'</div>'
        )
    partes.append("</section>")

    # Grade de Gabarito + Comentários
    partes.append(f'<section class="page-break"><div class="section-banner">Gabarito Oficial & Comentários — {esc(titulo)}</div>')
    partes.append('<div class="gab-grid">')
    for q in questoes:
        partes.append(f'<div class="gab-cell"><strong>{q["numero_prova"]:02d}</strong>: {LETRAS[q["correta"]]}</div>')
    partes.append('</div>')

    for q in questoes:
        partes.append(
            f'<div class="com-item">'
            f'<span class="com-tag">Q{q["numero_prova"]:02d} • {esc(q["disciplina"])} • Resp: {LETRAS[q["correta"]]}</span> '
            f'<span>{esc(q["comentario"])}</span>'
            f'</div>'
        )
    partes.append("</section>")
    return "\n".join(partes)


def render_guia_html(guia: dict) -> str:
    partes = ['<section class="page-break"><div class="section-banner">Caderno de Revisão Direcionada (Blocos II e III)</div>']

    partes.append('<h2 class="bloco-title">1. Direito Constitucional Essencial (Arts. 5º e 144 da CF/88)</h2>')
    for t in guia.get("resumo_constitucional", []):
        partes.append(
            f'<div class="study-card"><h4>{esc(t.get("titulo"))}</h4>'
            f'<p>{esc(t.get("texto") or t.get("resumo"))}</p>'
            f'<p class="trap"><strong>Pegadinha de prova:</strong> {esc(t.get("pegadinha") or t.get("pegadinha_de_prova"))}</p></div>'
        )

    partes.append('<h2 class="bloco-title">2. Linha do Tempo — História de Pernambuco</h2>')
    for h in guia.get("resumo_historia_pe", []):
        partes.append(
            f'<div class="study-card"><h4>{esc(h.get("ano"))} — {esc(h.get("titulo") or h.get("evento") or h.get("marco"))}</h4>'
            f'<p>{esc(h.get("resumo"))}</p>'
            f'<p class="trap"><strong>Foco AOCP:</strong> {esc(h.get("ponto_chave") or h.get("foco_aocp"))}</p></div>'
        )

    partes.append('<h2 class="bloco-title">3. Folha de Fórmulas — Física e Matemática</h2><table class="formula-table"><thead><tr><th>Conceito</th><th>Fórmula</th><th>Quando Usar</th></tr></thead><tbody>')
    for f in guia.get("formulas_bloco2", []):
        partes.append(f'<tr><td><strong>{esc(f.get("nome"))}</strong></td><td class="mono">{esc(f.get("formula"))}</td><td>{esc(f.get("quando_usar") or f.get("uso"))}</td></tr>')
    partes.append('</tbody></table></section>')

    # Redação
    red = guia.get("guia_redacao", {})
    partes.append('<section class="page-break"><div class="section-banner">Guia Prático da Redação (15 a 20 Linhas • 40 Pontos)</div>')
    partes.append(f'<div class="study-card"><h4>Regras do Edital</h4><p>{esc(red.get("regras_edital") if isinstance(red.get("regras_edital"), str) else json.dumps(red.get("regras_edital"), ensure_ascii=False))}</p></div>')

    est = red.get("estrutura_4_paragrafos")
    if isinstance(est, list):
        est_html = "".join(f"<li>{esc(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))}</li>" for x in est)
    elif isinstance(est, dict):
        est_html = "".join(f"<li><strong>{esc(k)}:</strong> {esc(v)}</li>" for k, v in est.items())
    else:
        est_html = f"<li>{esc(est)}</li>"
    partes.append(f'<div class="study-card"><h4>Estrutura Calibrada (4 Parágrafos em 18–20 Linhas)</h4><ul>{est_html}</ul></div>')

    chk = red.get("checklist_correcao", [])
    partes.append('<div class="study-card"><h4>Checklist Antes de Passar a Limpo</h4><ul>' + "".join(f"<li>{esc(c)}</li>" for c in chk) + '</ul></div>')

    partes.append('<h2 class="bloco-title">5 Propostas Inéditas de Redação Estilo CBM PE</h2>')
    for idx, tema in enumerate(red.get("temas_provaveis", []), 1):
        args = tema.get("argumentos") or tema.get("argumentos_possiveis") or []
        args_html = "".join(f"<li>{esc(a)}</li>" for a in args) if isinstance(args, list) else f"<li>{esc(args)}</li>"
        partes.append(
            f'<div class="study-card"><h4>Proposta {idx}: {esc(tema.get("titulo"))}</h4>'
            f'<p><strong>Frase-tema:</strong> {esc(tema.get("frase_tema"))}</p>'
            f'<p><strong>Argumentos sugeridos:</strong></p><ul>{args_html}</ul>'
            f'<p class="trap"><strong>Proposta de intervenção:</strong> {esc(tema.get("proposta_intervencao") or tema.get("intervencao"))}</p></div>'
        )
    partes.append("</section>")
    return "\n".join(partes)


def compilar() -> None:
    sim1, sim2, guia = validar_e_organizar()

    doc_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Kit Completo Reta Final CBM PE 2027 — Estilo Instituto AOCP</title>
  <style>
    @page {{ size: A4; margin: 16mm 15mm 18mm 15mm; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'Fira Sans', 'DejaVu Sans', Arial, sans-serif; color: #1c1917; font-size: 9.8pt; line-height: 1.45; margin: 0; }}
    .cover {{
      min-height: 255mm; background: linear-gradient(155deg, #1c1917 0%, #450a0a 60%, #7f1d1d 100%);
      color: #fafaf9; padding: 34mm 20mm; border-radius: 6px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .cover-badge {{ display: inline-block; background: #f59e0b; color: #1c1917; font-weight: 800; padding: 6px 14px; border-radius: 999px; font-size: 9pt; letter-spacing: 0.06em; text-transform: uppercase; }}
    .cover h1 {{ font-size: 28pt; line-height: 1.12; margin: 18px 0 12px; }}
    .cover h2 {{ font-size: 13pt; font-weight: 400; color: #fde68a; margin: 0 0 24px; }}
    .cover-box {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.2); border-radius: 10px; padding: 16px 20px; }}
    .cover-box ul {{ margin: 8px 0 0 18px; padding: 0; }}
    .cover-box li {{ margin-bottom: 6px; font-size: 10.5pt; }}
    .cover-foot {{ font-size: 8.5pt; color: #d6d3d1; border-top: 1px solid rgba(255,255,255,0.2); padding-top: 12px; }}

    .page-break {{ page-break-before: always; }}
    .section-banner {{ background: #991b1b; color: #fff; padding: 10px 14px; font-size: 13pt; font-weight: 800; border-radius: 6px; margin-bottom: 12px; }}
    .intro-note {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 8px 12px; font-size: 9pt; margin-bottom: 14px; }}
    .bloco-title {{ color: #991b1b; border-bottom: 2px solid #991b1b; padding-bottom: 3px; font-size: 11.5pt; margin: 16px 0 8px; page-break-after: avoid; }}
    .disc-title {{ color: #44403c; font-size: 10.2pt; margin: 10px 0 6px; text-transform: uppercase; letter-spacing: 0.04em; page-break-after: avoid; }}

    .q-card {{ border: 1px solid #e7e5e4; border-radius: 6px; padding: 9px 12px; margin-bottom: 10px; page-break-inside: avoid; }}
    .q-num {{ font-weight: 800; color: #b91c1c; font-size: 9pt; margin-bottom: 3px; }}
    .q-enun {{ font-weight: 600; margin-bottom: 6px; }}
    .q-alts {{ padding-left: 4px; }}
    .alt {{ margin-bottom: 2.5px; font-size: 9.2pt; }}

    .gab-grid {{ display: grid; grid-template-columns: repeat(10, 1fr); gap: 5px; margin: 10px 0 16px; }}
    .gab-cell {{ border: 1px solid #d6d3d1; border-radius: 4px; padding: 4px; text-align: center; font-size: 8.5pt; background: #fafaf9; }}
    .com-item {{ border-bottom: 1px solid #e7e5e4; padding: 6px 0; font-size: 8.9pt; page-break-inside: avoid; }}
    .com-tag {{ font-weight: 800; color: #991b1b; }}

    .study-card {{ border: 1px solid #d6d3d1; border-radius: 6px; padding: 10px 12px; margin-bottom: 10px; page-break-inside: avoid; }}
    .study-card h4 {{ margin: 0 0 5px; color: #7f1d1d; font-size: 10.2pt; }}
    .study-card p, .study-card ul {{ margin: 4px 0; }}
    .study-card ul {{ padding-left: 18px; }}
    .trap {{ background: #fef2f2; border-left: 3px solid #dc2626; padding: 5px 8px; margin-top: 6px; font-size: 8.8pt; }}

    .formula-table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 8.8pt; }}
    .formula-table th {{ background: #292524; color: #fff; text-align: left; padding: 6px 8px; }}
    .formula-table td {{ border: 1px solid #d6d3d1; padding: 6px 8px; vertical-align: top; }}
    .mono {{ font-family: 'Fira Mono', 'DejaVu Sans Mono', monospace; font-weight: 700; color: #991b1b; }}
  </style>
</head>
<body>
  <div class="cover">
    <div>
      <span class="cover-badge">Edição Reta Final 2027 • Padrão Instituto AOCP</span>
      <h1>Kit Completo de Simulados & Revisão — Soldado CBM PE</h1>
      <h2>120 Questões Inéditas Comentadas + Caderno Direcionado + Guia de Redação</h2>
      <div class="cover-box">
        <strong>O que está incluído neste material (100% entregue neste PDF):</strong>
        <ul>
          <li><strong>Simulado Completo 01 (60 questões)</strong> no peso exato dos 3 Blocos da banca AOCP + Gabarito Comentado</li>
          <li><strong>Simulado Completo 02 (60 questões)</strong> inédito + Gabarito Comentado questão a questão</li>
          <li><strong>Caderno de Revisão Direcionada:</strong> Direito Constitucional (Arts. 5º e 144), Linha do Tempo de História de Pernambuco e Folha de Fórmulas (Física e Matemática)</li>
          <li><strong>Guia Prático da Redação Dissertativa (15 a 20 linhas • 40 pontos)</strong> com estrutura pronta e 5 propostas inéditas</li>
        </ul>
      </div>
    </div>
    <div class="cover-foot">
      <strong>Norteia Lab Estudos</strong> • Suporte: contato.norteialab+estudos@gmail.com<br/>
      Material educacional autoral e independente para treinamento de concursos públicos, sem vínculo institucional com o CBM PE ou Instituto AOCP. Este material auxilia nos estudos, mas não garante aprovação. Acompanhe sempre o edital oficial e retificações no site oficial da banca e no Diário Oficial.
    </div>
  </div>

  {render_simulado_html("SIMULADO COMPLETO 01 — SOLDADO CBM PE (60 QUESTÕES)", sim1)}
  {render_simulado_html("SIMULADO COMPLETO 02 — SOLDADO CBM PE (60 QUESTÕES)", sim2)}
  {render_guia_html(guia)}
</body>
</html>
"""

    HTML_FILE.write_text(doc_html, encoding="utf-8")
    print(f"HTML gerado: {HTML_FILE}")

    subprocess.run([
        "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--print-to-pdf={PDF_FILE}", "--print-to-pdf-no-header",
        HTML_FILE.as_uri()
    ], check=True)
    print(f"PDF compilado com sucesso: {PDF_FILE} ({PDF_FILE.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    compilar()
