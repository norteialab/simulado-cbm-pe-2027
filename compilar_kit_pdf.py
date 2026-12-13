#!/usr/bin/env python3
"""
Compilador Editorial V2 do Produto Kiwify — Kit Completo Reta Final CBM PE 2027
Valida rigorosamente 180 questões (3 simulados completos de 60q no peso exato AOCP),
integra os 9 Mapas Mentais com 27 Mnemônicos Engraçados, Caderno de Revisão e
as 10 Propostas de Redação com Espelho Parágrafo por Parágrafo, e renderiza o PDF final.
"""

from __future__ import annotations
import html
import json
import re
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PARTES_DIR = BASE_DIR / "produto_kiwify" / "partes"
SITE_DIR = BASE_DIR / "site"
OUT_DIR = BASE_DIR / "produto_kiwify"
HTML_FILE = OUT_DIR / "kit_cbm_pe_2027.html"
PDF_FILE = OUT_DIR / "Kit_Completo_CBM_PE_2027_AOCP.pdf"
JSON_CONSOLIDADO = OUT_DIR / "banco_180_questoes.json"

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


def validar_e_organizar() -> tuple[list[dict], list[dict], list[dict], list[dict], dict, dict]:
    b1 = json.loads((PARTES_DIR / "bloco1_60q.json").read_text(encoding="utf-8"))
    b2 = json.loads((PARTES_DIR / "bloco2_20q.json").read_text(encoding="utf-8"))
    b3 = json.loads((PARTES_DIR / "bloco3_40q.json").read_text(encoding="utf-8"))
    s3 = json.loads((PARTES_DIR / "simulado3_60q.json").read_text(encoding="utf-8"))
    mapas = json.loads((SITE_DIR / "mapas_mentais.json").read_text(encoding="utf-8"))
    guia = json.loads((PARTES_DIR / "guia_resumo_redacao.json").read_text(encoding="utf-8"))
    red10 = json.loads((PARTES_DIR / "redacoes_10_espelhos.json").read_text(encoding="utf-8"))

    todas = b1 + b2 + b3 + s3
    assert len(todas) == 180, f"Esperado 180 questões, encontrado {len(todas)}"
    assert len(mapas) == 9, f"Esperado 9 mapas mentais, encontrado {len(mapas)}"
    assert len(red10.get("propostas", [])) == 10, "Esperado 10 propostas de redação"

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
        raise ValueError("Erros de QA:\n" + "\n".join(erros))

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
    sim3 = ordenar_simulado(3)
    JSON_CONSOLIDADO.write_text(
        json.dumps({"simulado_1": sim1, "simulado_2": sim2, "simulado_3": sim3}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return sim1, sim2, sim3, mapas, guia, red10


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
            f'<div class="q-card"><div class="q-num">Questão {q["numero_prova"]:02d}</div>'
            f'<div class="q-enun">{esc(q["enunciado"])}</div><div class="q-alts">{alts_html}</div></div>'
        )
    partes.append("</section>")

    partes.append(f'<section class="page-break"><div class="section-banner">Gabarito & Comentários — {esc(titulo)}</div><div class="gab-grid">')
    for q in questoes:
        partes.append(f'<div class="gab-cell"><strong>{q["numero_prova"]:02d}</strong>: {LETRAS[q["correta"]]}</div>')
    partes.append('</div>')
    for q in questoes:
        partes.append(
            f'<div class="com-item"><span class="com-tag">Q{q["numero_prova"]:02d} • {esc(q["disciplina"])} • {LETRAS[q["correta"]]}</span> '
            f'<span>{esc(q["comentario"])}</span></div>'
        )
    partes.append("</section>")
    return "\n".join(partes)


def render_mapas_html(mapas: list[dict]) -> str:
    partes = ['<section class="page-break"><div class="section-banner">9 Mapas Mentais Visuais + 27 Mnemônicos Engraçados</div>']
    for idx, m in enumerate(mapas):
        brk = ' class="page-break"' if idx > 0 and idx % 2 == 0 else ''
        ramos_html = "".join(
            f'<div class="mm-ramo"><h4>{esc(r["titulo"])}</h4><ul>'
            + "".join(f'<li>{esc(i)}</li>' for i in r["itens"])
            + '</ul></div>'
            for r in m["ramos"]
        )
        mnem_html = "".join(
            f'<div class="mm-mnem"><strong>{esc(mn["apelido"])}</strong>: "{esc(mn["frase"])}" — <em>{esc(mn["explicacao_engracada"])}</em></div>'
            for mn in m["mnemonicos"]
        )
        partes.append(
            f'<div{brk}><div class="mm-box">'
            f'<div class="mm-head"><span>{esc(m["bloco"])} • {esc(m["peso_prova"])}</span><h3>{esc(m["disciplina"])} — {esc(m["titulo_mapa"])}</h3></div>'
            f'<div class="mm-grid">{ramos_html}</div>'
            f'<div class="mm-mnem-wrap"><div class="mm-mnem-lbl">Mnemônicos para Fixar na Hora da Prova</div>{mnem_html}</div>'
            f'</div></div>'
        )
    partes.append("</section>")
    return "\n".join(partes)


def render_revisao_html(guia: dict) -> str:
    partes = ['<section class="page-break"><div class="section-banner">Caderno de Revisão Direcionada (Constitucional, História de PE e Fórmulas)</div>']
    partes.append('<h2 class="bloco-title">1. Direito Constitucional Essencial (Arts. 5º e 144 da CF/88)</h2>')
    for t in guia.get("resumo_constitucional", []):
        partes.append(
            f'<div class="study-card"><h4>{esc(t.get("titulo"))}</h4>'
            f'<p>{esc(t.get("texto_direto") or t.get("texto") or t.get("resumo"))}</p>'
            f'<p class="trap"><strong>Pegadinha de prova:</strong> {esc(t.get("pegadinha_de_prova") or t.get("pegadinha"))}</p></div>'
        )

    partes.append('<h2 class="bloco-title">2. Linha do Tempo — História de Pernambuco</h2>')
    for h in guia.get("resumo_historia_pe", []):
        partes.append(
            f'<div class="study-card"><h4>{esc(h.get("ano"))} — {esc(h.get("marco") or h.get("titulo") or h.get("evento"))}</h4>'
            f'<p>{esc(h.get("resumo_objetivo") or h.get("resumo"))}</p>'
            f'<p class="trap"><strong>Foco AOCP:</strong> {esc(h.get("ponto_chave_aocp") or h.get("ponto_chave") or h.get("foco_aocp"))}</p></div>'
        )

    partes.append('<h2 class="bloco-title">3. Folha de Fórmulas — Física e Matemática</h2><table class="formula-table"><thead><tr><th>Conceito</th><th>Fórmula</th><th>Quando Usar</th></tr></thead><tbody>')
    for f in guia.get("formulas_bloco2", []):
        partes.append(f'<tr><td><strong>{esc(f.get("nome"))}</strong></td><td class="mono">{esc(f.get("formula"))}</td><td>{esc(f.get("quando_usar") or f.get("uso"))}</td></tr>')
    partes.append('</tbody></table></section>')
    return "\n".join(partes)


def render_redacoes_10_html(red10: dict) -> str:
    g = red10["guia_geral"]
    partes = ['<section class="page-break"><div class="section-banner">Guia Completo da Redação (15 a 20 Linhas • 40 Pontos) + 10 Espelhos</div>']
    partes.append(f'<div class="study-card"><h4>Regras do Edital</h4><p>{esc(g["regras"])}</p></div>')
    partes.append('<div class="study-card"><h4>Estrutura Calibrada (4 Parágrafos em 15–20 Linhas)</h4><ul>'
                  + "".join(f'<li><strong>{esc(d["etapa"])} ({esc(d["linhas"])}):</strong> {esc(d["funcao"])}</li>' for d in g["distribuicao_linhas"])
                  + '</ul></div>')

    for p in red10["propostas"]:
        e = p["espelho"]
        partes.append(
            f'<div class="study-card" style="margin-top:10px;">'
            f'<h4>Proposta {p["id"]:02d} ({esc(p["eixo"])}): {esc(p["titulo"])}</h4>'
            f'<p><strong>Frase-tema:</strong> "{esc(p["frase_tema"])}"</p>'
            f'<p><strong>1º Parágrafo — Introdução ({esc(e["p1_introducao"]["linhas"])}):</strong> {esc(e["p1_introducao"]["o_que_escrever"])}<br/><em>Modelo de abertura:</em> "{esc(e["p1_introducao"]["modelo_pronto"])}"</p>'
            f'<p><strong>2º Parágrafo — Desenvolvimento 1 ({esc(e["p2_desenvolvimento_1"]["linhas"])}):</strong> {esc(e["p2_desenvolvimento_1"]["o_que_escrever"])} <em>(Repertório: {esc(e["p2_desenvolvimento_1"]["repertorio_ou_dado"])})</em></p>'
            f'<p><strong>3º Parágrafo — Desenvolvimento 2 ({esc(e["p3_desenvolvimento_2"]["linhas"])}):</strong> {esc(e["p3_desenvolvimento_2"]["o_que_escrever"])} <em>(Repertório: {esc(e["p3_desenvolvimento_2"]["repertorio_ou_dado"])})</em></p>'
            f'<p><strong>4º Parágrafo — Conclusão ({esc(e["p4_conclusao"]["linhas"])}):</strong> {esc(e["p4_conclusao"]["o_que_escrever"])}<br/><strong>Intervenção:</strong> {esc(e["p4_conclusao"]["intervencao_4_elementos"])}</p>'
            f'<p class="trap"><strong>Cuidados neste tema:</strong> {esc(" • ".join(p.get("cuidados_no_tema", [])))}</p>'
            f'</div>'
        )
    partes.append("</section>")
    return "\n".join(partes)


def compilar() -> None:
    sim1, sim2, sim3, mapas, guia, red10 = validar_e_organizar()

    doc_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Kit Completo Reta Final CBM PE 2027 — 180 Questões, 9 Mapas Mentais e 10 Redações</title>
  <style>
    @page {{ size: A4; margin: 15mm 14mm 17mm 14mm; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'Fira Sans', 'DejaVu Sans', Arial, sans-serif; color: #1c1917; font-size: 9.4pt; line-height: 1.42; margin: 0; }}
    .cover {{
      min-height: 256mm; background: linear-gradient(155deg, #11131a 0%, #450a0a 58%, #7f1d1d 100%);
      color: #fafaf9; padding: 30mm 18mm; border-radius: 6px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .cover-badge {{ display: inline-block; background: #f59e0b; color: #11131a; font-weight: 800; padding: 6px 14px; border-radius: 999px; font-size: 8.8pt; letter-spacing: 0.06em; text-transform: uppercase; }}
    .cover h1 {{ font-size: 26pt; line-height: 1.12; margin: 18px 0 10px; }}
    .cover h2 {{ font-size: 12.5pt; font-weight: 400; color: #fde68a; margin: 0 0 22px; }}
    .cover-box {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.22); border-radius: 10px; padding: 16px 20px; }}
    .cover-box ul {{ margin: 8px 0 0 18px; padding: 0; }}
    .cover-box li {{ margin-bottom: 7px; font-size: 10pt; }}
    .cover-foot {{ font-size: 8.2pt; color: #d6d3d1; border-top: 1px solid rgba(255,255,255,0.2); padding-top: 12px; }}

    .page-break {{ page-break-before: always; }}
    .section-banner {{ background: #991b1b; color: #fff; padding: 9px 14px; font-size: 12.5pt; font-weight: 800; border-radius: 6px; margin-bottom: 12px; }}
    .intro-note {{ background: #fef3c7; border-left: 4px solid #d97706; padding: 8px 12px; font-size: 8.8pt; margin-bottom: 12px; }}
    .bloco-title {{ color: #991b1b; border-bottom: 2px solid #991b1b; padding-bottom: 3px; font-size: 11pt; margin: 14px 0 7px; page-break-after: avoid; }}
    .disc-title {{ color: #44403c; font-size: 9.8pt; margin: 9px 0 5px; text-transform: uppercase; letter-spacing: 0.04em; page-break-after: avoid; }}

    .q-card {{ border: 1px solid #e7e5e4; border-radius: 6px; padding: 8px 11px; margin-bottom: 9px; page-break-inside: avoid; }}
    .q-num {{ font-weight: 800; color: #b91c1c; font-size: 8.8pt; margin-bottom: 2px; }}
    .q-enun {{ font-weight: 600; margin-bottom: 5px; }}
    .alt {{ margin-bottom: 2px; font-size: 8.9pt; }}

    .gab-grid {{ display: grid; grid-template-columns: repeat(10, 1fr); gap: 5px; margin: 10px 0 14px; }}
    .gab-cell {{ border: 1px solid #d6d3d1; border-radius: 4px; padding: 4px; text-align: center; font-size: 8.4pt; background: #fafaf9; }}
    .com-item {{ border-bottom: 1px solid #e7e5e4; padding: 5px 0; font-size: 8.6pt; page-break-inside: avoid; }}
    .com-tag {{ font-weight: 800; color: #991b1b; }}

    .mm-box {{ border: 1.5px solid #d6d3d1; border-radius: 8px; padding: 11px 13px; margin-bottom: 14px; page-break-inside: avoid; }}
    .mm-head span {{ font-size: 7.8pt; font-weight: 800; color: #b91c1c; text-transform: uppercase; }}
    .mm-head h3 {{ margin: 2px 0 8px; font-size: 11pt; color: #11131a; }}
    .mm-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; }}
    .mm-ramo {{ background: #fafaf9; border: 1px solid #e7e5e4; border-top: 3px solid #b91c1c; border-radius: 6px; padding: 7px 9px; }}
    .mm-ramo h4 {{ margin: 0 0 4px; font-size: 9pt; color: #7f1d1d; }}
    .mm-ramo ul {{ margin: 0; padding-left: 14px; font-size: 8.2pt; }}
    .mm-mnem-wrap {{ background: #fffbeb; border: 1px solid #fcd34d; border-radius: 6px; padding: 7px 10px; }}
    .mm-mnem-lbl {{ font-size: 8.2pt; font-weight: 800; color: #92400e; text-transform: uppercase; margin-bottom: 4px; }}
    .mm-mnem {{ font-size: 8.3pt; margin-bottom: 4px; }}

    .study-card {{ border: 1px solid #d6d3d1; border-radius: 6px; padding: 9px 12px; margin-bottom: 9px; page-break-inside: avoid; }}
    .study-card h4 {{ margin: 0 0 5px; color: #7f1d1d; font-size: 9.8pt; }}
    .study-card p, .study-card ul {{ margin: 4px 0; }}
    .study-card ul {{ padding-left: 16px; }}
    .trap {{ background: #fef2f2; border-left: 3px solid #dc2626; padding: 5px 8px; margin-top: 5px; font-size: 8.4pt; }}

    .formula-table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 8.5pt; }}
    .formula-table th {{ background: #292524; color: #fff; text-align: left; padding: 6px 8px; }}
    .formula-table td {{ border: 1px solid #d6d3d1; padding: 6px 8px; vertical-align: top; }}
    .mono {{ font-family: 'Fira Mono', 'DejaVu Sans Mono', monospace; font-weight: 700; color: #991b1b; }}
  </style>
</head>
<body>
  <div class="cover">
    <div>
      <span class="cover-badge">Edição Reta Final 2027 • Padrão Instituto AOCP</span>
      <h1>Kit Completo de Aprovação — Soldado CBM PE 2027</h1>
      <h2>180 Questões Inéditas Comentadas • 9 Mapas Mentais com 27 Mnemônicos • 10 Espelhos de Redação</h2>
      <div class="cover-box">
        <strong>Conteúdo completo deste caderno digital:</strong>
        <ul>
          <li><strong>3 Simulados Completos (60 questões cada = 180 questões inéditas)</strong> no peso exato dos 3 Blocos da banca Instituto AOCP + gabaritos comentados</li>
          <li><strong>9 Mapas Mentais Visuais + 27 Mnemônicos Engraçados</strong> cobrindo todas as 9 disciplinas do edital</li>
          <li><strong>Caderno de Revisão Direcionada:</strong> Direito Constitucional (Arts. 5º e 144), Linha do Tempo de História de PE e 10 Fórmulas de Física e Matemática</li>
          <li><strong>Guia da Redação (15 a 20 linhas • 40 pts) + 10 Propostas Inéditas</strong> com espelho detalhado parágrafo por parágrafo</li>
        </ul>
      </div>
    </div>
    <div class="cover-foot">
      <strong>Norteia Lab Estudos</strong> • Atendimento: contato.norteialab@gmail.com<br/>
      Material educacional autoral e independente, sem vínculo institucional com o CBM PE ou Instituto AOCP. Acompanhe sempre o edital e eventuais retificações diretamente no site oficial da banca e no Diário Oficial.
    </div>
  </div>

  {render_simulado_html("SIMULADO COMPLETO 01 — SOLDADO CBM PE (60 QUESTÕES)", sim1)}
  {render_simulado_html("SIMULADO COMPLETO 02 — SOLDADO CBM PE (60 QUESTÕES)", sim2)}
  {render_simulado_html("SIMULADO COMPLETO 03 — SOLDADO CBM PE (60 QUESTÕES)", sim3)}
  {render_mapas_html(mapas)}
  {render_revisao_html(guia)}
  {render_redacoes_10_html(red10)}
</body>
</html>
"""

    HTML_FILE.write_text(doc_html, encoding="utf-8")
    subprocess.run([
        "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--print-to-pdf={PDF_FILE}", "--no-pdf-header-footer",
        HTML_FILE.as_uri()
    ], check=True)
    print(f"PDF V2 compilado com sucesso: {PDF_FILE} ({PDF_FILE.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    compilar()
