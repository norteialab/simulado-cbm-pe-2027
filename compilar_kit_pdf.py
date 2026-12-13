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


ILUST_DIR = OUT_DIR / "ilustracoes"
ILUST_POR_DISCIPLINA = {
    "Língua Portuguesa": "ilust_01_portugues.jpg",
    "Matemática": "ilust_02_matematica.jpg",
    "Informática": "ilust_03_informatica.jpg",
    "Raciocínio Lógico": "ilust_04_rlm.jpg",
    "Física": "ilust_05_fisica.jpg",
    "Biologia": "ilust_06_biologia.jpg",
    "Direito Constitucional": "ilust_07_constitucional.jpg",
    "Atualidades": "ilust_08_atualidades.jpg",
}

SVG_HISTORIA_PE = """
<svg viewBox="0 0 880 440" width="100%" style="display:block;border-radius:10px;" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="skyPE" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="65%" stop-color="#bae6fd"/>
      <stop offset="100%" stop-color="#fef3c7"/>
    </linearGradient>
    <linearGradient id="seaPE" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0284c7"/>
      <stop offset="100%" stop-color="#0ea5e9"/>
    </linearGradient>
  </defs>
  <rect width="880" height="440" fill="url(#skyPE)"/>
  <circle cx="720" cy="95" r="52" fill="#facc15"/>
  <circle cx="720" cy="95" r="66" fill="#fde047" opacity="0.35"/>
  <rect y="290" width="880" height="150" fill="url(#seaPE)"/>
  <path d="M0 320 Q120 305 240 320 T480 320 T720 320 T880 320 L880 440 L0 440 Z" fill="#0369a1" opacity="0.35"/>
  <!-- Ladeira verde de Olinda -->
  <path d="M0 240 Q180 185 380 265 L430 330 L0 330 Z" fill="#16a34a"/>
  <path d="M0 275 Q170 225 360 295 L410 345 L0 345 Z" fill="#22c55e"/>
  <!-- Casario colonial colorido de Olinda -->
  <rect x="40" y="190" width="66" height="82" rx="4" fill="#ef4444"/>
  <polygon points="34,192 73,156 112,192" fill="#991b1b"/>
  <rect x="54" y="210" width="14" height="22" rx="2" fill="#fef3c7"/>
  <rect x="78" y="210" width="14" height="22" rx="2" fill="#fef3c7"/>
  <rect x="112" y="175" width="72" height="96" rx="4" fill="#f59e0b"/>
  <polygon points="106,177 148,140 190,177" fill="#b45309"/>
  <rect x="128" y="198" width="14" height="24" rx="2" fill="#fff"/>
  <rect x="154" y="198" width="14" height="24" rx="2" fill="#fff"/>
  <rect x="190" y="200" width="68" height="78" rx="4" fill="#3b82f6"/>
  <polygon points="184,202 224,168 264,202" fill="#1d4ed8"/>
  <rect x="206" y="220" width="14" height="22" rx="2" fill="#fef3c7"/>
  <rect x="230" y="220" width="14" height="22" rx="2" fill="#fef3c7"/>
  <rect x="264" y="215" width="64" height="72" rx="4" fill="#ec4899"/>
  <polygon points="258,217 296,184 334,217" fill="#be185d"/>
  <rect x="280" y="234" width="13" height="20" rx="2" fill="#fff"/>
  <rect x="302" y="234" width="13" height="20" rx="2" fill="#fff"/>
  <!-- Veleiro colonial no Porto do Recife -->
  <path d="M520 330 L645 330 L625 362 L540 362 Z" fill="#78350f"/>
  <rect x="578" y="228" width="7" height="104" fill="#451a03"/>
  <path d="M585 235 Q640 270 585 318 Z" fill="#fffbeb"/>
  <path d="M578 248 Q535 280 578 315 Z" fill="#fef3c7"/>
  <!-- Sombrinha de Frevo vibrante flutuando -->
  <g transform="translate(465,120) rotate(-14)">
    <line x1="0" y1="0" x2="0" y2="110" stroke="#78350f" stroke-width="6" stroke-linecap="round"/>
    <path d="M-85 10 Q-42 -58 0 -58 L0 10 Z" fill="#ef4444"/>
    <path d="M0 -58 Q42 -58 85 10 L0 10 Z" fill="#2563eb"/>
    <path d="M-45 10 Q-22 -55 0 -58 L-5 10 Z" fill="#facc15"/>
    <path d="M0 -58 Q22 -55 45 10 L5 10 Z" fill="#22c55e"/>
    <circle cx="0" cy="-60" r="6" fill="#f59e0b"/>
  </g>
</svg>
"""


def render_mapas_html(mapas: list[dict]) -> str:
    partes = []
    postit_palettes = [
        ("#fffbeb", "#f59e0b", "#b45309"),
        ("#eff6ff", "#3b82f6", "#1d4ed8"),
        ("#f0fdf4", "#22c55e", "#15803d"),
    ]
    for idx, m in enumerate(mapas, 1):
        cor = m.get("cor") or "#b91c1c"
        mais_cai = "".join(
            f'<span class="cai-pill" style="border-color:{esc(cor)};color:{esc(cor)};">{esc(t)}</span>'
            for t in m.get("o_que_mais_cai", [])
        )
        ramos_html = "".join(
            f'<div class="mm-ramo" style="border-top:4px solid {esc(cor)};">'
            f'<h4 style="color:{esc(cor)};">{esc(r["titulo"])}</h4><ul>'
            + "".join(f'<li>{esc(i)}</li>' for i in r["itens"])
            + '</ul></div>'
            for r in m["ramos"]
        )

        # PÁGINA A: MAPA MENTAL COLORIDO + O QUE A BANCA MAIS COBRA
        partes.append(
            f'<section class="page-break">'
            f'<div class="mm-banner" style="background:{esc(cor)};">'
            f'<div class="mm-banner-sub">MAPA MENTAL {idx:02d}/09 • {esc(m["bloco"])} • {esc(m["peso_prova"])} NA PROVA</div>'
            f'<h2>{esc(m.get("icone",""))} {esc(m["disciplina"])} — {esc(m["titulo_mapa"])}</h2>'
            f'</div>'
            f'<div class="cai-box"><div class="cai-lbl">🎯 O que a banca Instituto AOCP mais cobra nesta disciplina:</div><div class="cai-list">{mais_cai}</div></div>'
            f'<div class="mm-center-wrap"><div class="mm-center-node" style="background:{esc(cor)};">{esc(m.get("icone",""))} {esc(m["centro"])}</div></div>'
            f'<div class="mm-grid">{ramos_html}</div>'
            f'<div class="map-tip" style="border-left-color:{esc(cor)};">'
            f'<strong>📌 Como revisar esta folha:</strong> leia os 4 ramos em voz alta (2 minutos), tampe os itens e tente puxar os conceitos de cabeça. Na página seguinte está sua <strong>Folha A4 Ilustrada de Mnemônicos Engraçados</strong>!'
            f'</div>'
            f'</section>'
        )

        # PÁGINA B: FOLHA A4 PÔSTER ILUSTRADA DE MNEMÔNICOS ENGRAÇADOS
        ilust_nome = ILUST_POR_DISCIPLINA.get(m["disciplina"])
        if ilust_nome and (ILUST_DIR / ilust_nome).exists():
            ilust_html = f'<img class="poster-img" src="{(ILUST_DIR / ilust_nome).as_uri()}" alt="{esc(m["disciplina"])}" />'
        else:
            ilust_html = SVG_HISTORIA_PE

        mnem_cards = []
        for mi, mn in enumerate(m["mnemonicos"]):
            bg_c, bd_c, tit_c = postit_palettes[mi % len(postit_palettes)]
            mnem_cards.append(
                f'<div class="poster-card" style="background:{bg_c};border:2px solid {bd_c};">'
                f'<div class="poster-card-title" style="color:{tit_c};">😂 {esc(mn["apelido"])}</div>'
                f'<div class="poster-card-frase">"{esc(mn["frase"])}"</div>'
                f'<div class="poster-card-exp">{esc(mn["explicacao_engracada"])}</div>'
                f'</div>'
            )

        partes.append(
            f'<section class="page-break">'
            f'<div class="poster-frame" style="border-color:{esc(cor)};">'
            f'<div class="poster-head" style="background:{esc(cor)};">'
            f'<span>FOLHA A4 DE MEMORIZAÇÃO VISUAL • {esc(m["disciplina"]).upper()}</span>'
            f'<h3>😂 Mnemônicos Engraçados para Nunca Mais Esquecer</h3>'
            f'</div>'
            f'<div class="poster-img-wrap">{ilust_html}</div>'
            f'<div class="poster-cards">{"".join(mnem_cards)}</div>'
            f'<div class="poster-foot">✂️ <strong>Dica de estudo:</strong> imprima esta folha A4 colorida e cole perto da sua mesa de estudos para revisar os macetes em 30 segundos!</div>'
            f'</div>'
            f'</section>'
        )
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


def render_guia_rapido_redacao_html(red10: dict) -> str:
    g = red10["guia_geral"]
    con = g.get("conectivos_coringa", {})
    partes = ['<section class="page-break"><div class="section-banner">Guia Rápido da Redação (15 a 20 Linhas • 40 Pontos)</div>']
    partes.append(f'<div class="study-card"><h4>Regras Oficiais da Banca Instituto AOCP</h4><p>{esc(g["regras"])}</p></div>')
    partes.append('<div class="study-card"><h4>Estrutura Calibrada (4 Parágrafos em 15–20 Linhas)</h4><ul>'
                  + "".join(f'<li><strong>{esc(d["etapa"])} ({esc(d["linhas"])}):</strong> {esc(d["funcao"])}</li>' for d in g["distribuicao_linhas"])
                  + '</ul></div>')
    partes.append(
        '<div class="study-card"><h4>Conectivos Coringa para Evitar Repetições</h4><ul>'
        f'<li><strong>Introdução:</strong> {esc(", ".join(con.get("introducao", [])))}</li>'
        f'<li><strong>Desenvolvimento 1:</strong> {esc(", ".join(con.get("desenvolvimento_1", [])))}</li>'
        f'<li><strong>Desenvolvimento 2:</strong> {esc(", ".join(con.get("desenvolvimento_2", [])))}</li>'
        f'<li><strong>Conclusão:</strong> {esc(", ".join(con.get("conclusao", [])))}</li>'
        '</ul></div>'
    )
    partes.append(
        '<div class="study-card"><h4>Checklist Antes de Passar a Limpo</h4><ul>'
        '<li>O texto tem no mínimo 15 e no máximo 20 linhas preenchidas (sem pular linhas entre parágrafos)?</li>'
        '<li>Manteve rigorosamente a 3ª pessoa (sem "eu acho" ou "nós devemos")?</li>'
        '<li>A tese apresentada na introdução foi realmente defendida nos parágrafos 2 e 3?</li>'
        '<li>A conclusão trouxe proposta de intervenção com 4 elementos (Quem faz + O quê + Como + Para quê)?</li>'
        '<li>Verificou crase, concordância verbal e acentuação antes de entregar a folha definitiva?</li>'
        '</ul></div></section>'
    )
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

    .mm-banner {{ color: #fff; padding: 12px 16px; border-radius: 8px; margin-bottom: 10px; }}
    .mm-banner-sub {{ font-size: 7.8pt; font-weight: 800; letter-spacing: 0.06em; opacity: 0.92; text-transform: uppercase; }}
    .mm-banner h2 {{ margin: 3px 0 0; font-size: 13.5pt; color: #fff; }}
    .cai-box {{ background: #fafaf9; border: 1px solid #d6d3d1; border-radius: 8px; padding: 8px 12px; margin-bottom: 10px; }}
    .cai-lbl {{ font-size: 8.2pt; font-weight: 800; color: #44403c; text-transform: uppercase; margin-bottom: 5px; }}
    .cai-list {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .cai-pill {{ font-size: 8.2pt; font-weight: 700; padding: 3px 9px; border-radius: 999px; border: 1.5px solid #b91c1c; background: #fff; }}
    .mm-center-wrap {{ text-align: center; margin: 8px 0 10px; }}
    .mm-center-node {{ display: inline-block; color: #fff; font-weight: 900; font-size: 10.5pt; padding: 7px 22px; border-radius: 999px; }}
    .mm-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-bottom: 11px; }}
    .mm-ramo {{ background: #fafaf9; border: 1px solid #e7e5e4; border-radius: 7px; padding: 9px 11px; }}
    .mm-ramo h4 {{ margin: 0 0 5px; font-size: 9.4pt; }}
    .mm-ramo ul {{ margin: 0; padding-left: 15px; font-size: 8.4pt; }}
    .mm-ramo li {{ margin-bottom: 3px; }}
    .mm-mnem-wrap {{ background: #fffbeb; border: 1.5px solid #f59e0b; border-radius: 8px; padding: 10px 12px; }}
    .mm-mnem-lbl {{ font-size: 8.6pt; font-weight: 900; color: #92400e; text-transform: uppercase; margin-bottom: 7px; }}
    .mm-mnem {{ background: #fff; border: 1px solid #fde68a; border-radius: 6px; padding: 7px 10px; margin-bottom: 6px; }}
    .mm-mnem:last-child {{ margin-bottom: 0; }}
    .mm-mnem-title {{ font-weight: 800; font-size: 8.8pt; color: #b45309; margin-bottom: 2px; }}
    .mm-mnem-frase {{ font-weight: 700; font-size: 8.5pt; color: #1c1917; margin-bottom: 2px; }}
    .mm-mnem-exp {{ font-size: 8.2pt; color: #57534e; }}
    .map-tip {{ background: #f5f5f4; border-left: 4px solid #b91c1c; border-radius: 6px; padding: 10px 12px; font-size: 8.8pt; color: #44403c; margin-top: 10px; }}
    .poster-frame {{ border: 2.5px dashed #b91c1c; border-radius: 12px; overflow: hidden; background: #ffffff; }}
    .poster-head {{ color: #fff; padding: 10px 16px; }}
    .poster-head span {{ font-size: 7.6pt; font-weight: 800; letter-spacing: 0.08em; opacity: 0.92; }}
    .poster-head h3 {{ margin: 2px 0 0; font-size: 13pt; color: #fff; }}
    .poster-img-wrap {{ padding: 12px 14px 6px; text-align: center; background: #fafaf9; }}
    .poster-img {{ width: 100%; max-height: 78mm; object-fit: cover; border-radius: 10px; border: 1px solid #e7e5e4; display: block; }}
    .poster-cards {{ padding: 10px 14px; display: grid; gap: 9px; }}
    .poster-card {{ border-radius: 9px; padding: 10px 13px; }}
    .poster-card-title {{ font-weight: 900; font-size: 10pt; margin-bottom: 3px; }}
    .poster-card-frase {{ font-weight: 700; font-size: 9.2pt; color: #11131a; margin-bottom: 3px; }}
    .poster-card-exp {{ font-size: 8.6pt; color: #44403c; line-height: 1.42; }}
    .poster-foot {{ background: #fef3c7; border-top: 1.5px solid #fcd34d; padding: 8px 14px; font-size: 8.2pt; color: #78350f; text-align: center; }}
    .toc-box {{ border: 1.5px solid #d6d3d1; border-radius: 10px; padding: 18px 22px; background: #fafaf9; }}
    .toc-item {{ display: flex; justify-content: space-between; border-bottom: 1px dashed #d6d3d1; padding: 9px 0; font-size: 10pt; }}
    .toc-item:last-child {{ border-bottom: none; }}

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
      <h1>Kit Completo de Simulados & Revisão — Soldado CBM PE 2027</h1>
      <h2>180 Questões 100% Exclusivas (3 Simulados) • 9 Mapas Mentais com 27 Mnemônicos • Caderno de Revisão</h2>
      <div class="cover-box">
        <strong>Conteúdo exclusivo deste caderno digital (sem repetir as questões do site gratuito):</strong>
        <ul>
          <li><strong>3 Simulados Completos (60 questões cada = 180 questões inéditas exclusivas)</strong> no peso exato dos 3 Blocos da banca Instituto AOCP + gabaritos comentados</li>
          <li><strong>9 Mapas Mentais Visuais + 27 Mnemônicos Engraçados</strong> (incluindo os 6 mapas exclusivos de Matemática, Informática, RLM, Física, Biologia e Atualidades)</li>
          <li><strong>Caderno de Revisão Direcionada:</strong> Direito Constitucional (Arts. 5º e 144), Linha do Tempo de História de PE e 10 Fórmulas de Física e Matemática</li>
          <li><strong>Guia Rápido de Estrutura da Redação (15 a 20 linhas • 40 pts):</strong> regras oficiais, divisão dos 4 parágrafos, conectivos e checklist final</li>
        </ul>
      </div>
    </div>
    <div class="cover-foot">
      <strong>Norteia Lab Estudos</strong> • Atendimento: contato.norteialab@gmail.com<br/>
      Material educacional autoral e independente, sem vínculo institucional com o CBM PE ou Instituto AOCP. Acompanhe sempre o edital e eventuais retificações diretamente no site oficial da banca e no Diário Oficial.
    </div>
  </div>

  <section class="page-break">
    <div class="section-banner">Sumário — Como Aproveitar Este Caderno ao Máximo</div>
    <div class="toc-box">
      <div class="toc-item"><strong>Parte 1 — 9 Mapas Mentais Coloridos + 27 Mnemônicos Engraçados (com o que a AOCP mais cobra)</strong><span>Logo a seguir</span></div>
      <div class="toc-item"><strong>Parte 2 — Caderno de Revisão Direcionada (Constitucional Arts. 5º e 144, História de PE e 10 Fórmulas)</strong><span>Após os Mapas</span></div>
      <div class="toc-item"><strong>Parte 3 — Guia Rápido de Estrutura da Redação (15 a 20 linhas • 40 pontos)</strong><span>Antes dos Simulados</span></div>
      <div class="toc-item"><strong>Parte 4 — Simulado Completo 01 (60 Questões Inéditas AOCP + Gabarito Comentado)</strong><span>Exclusivo do PDF</span></div>
      <div class="toc-item"><strong>Parte 5 — Simulado Completo 02 (60 Questões Inéditas AOCP + Gabarito Comentado)</strong><span>Exclusivo do PDF</span></div>
      <div class="toc-item"><strong>Parte 6 — Simulado Completo 03 (60 Questões Inéditas AOCP + Gabarito Comentado)</strong><span>Exclusivo do PDF</span></div>
    </div>
  </section>

  {render_mapas_html(mapas)}
  {render_revisao_html(guia)}
  {render_guia_rapido_redacao_html(red10)}
  {render_simulado_html("SIMULADO COMPLETO 01 — SOLDADO CBM PE (60 QUESTÕES)", sim1)}
  {render_simulado_html("SIMULADO COMPLETO 02 — SOLDADO CBM PE (60 QUESTÕES)", sim2)}
  {render_simulado_html("SIMULADO COMPLETO 03 — SOLDADO CBM PE (60 QUESTÕES)", sim3)}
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
