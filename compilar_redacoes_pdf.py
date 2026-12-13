#!/usr/bin/env python3
"""
Compilador Editorial V2 — Order Bump Kiwify (R$ 19,00) — Método Ativo de Treino
Oficina Completa de Redação CBM PE:
Para CADA um dos 15 temas exclusivos (0% repetição com o site e com o Kit R$ 47):
  - Página 1 (Treino Ativo): Tema + Texto de Apoio + Passo a Passo "Como Pensar" + Rascunho + Folha Pautada 20 Linhas
  - Página 2 (Gabarito após tentar): Redação Pronta Modelo (15–20 linhas) + Análise da Banca AOCP
+ Banco de 50 Repertórios Socioculturais Prontos.
"""

from __future__ import annotations
import html
import json
import shutil
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PARTES_DIR = BASE_DIR / "produto_kiwify" / "partes"
OUT_DIR = BASE_DIR / "produto_kiwify"
HTML_FILE = OUT_DIR / "caderno_15_redacoes.html"
PDF_FILE = OUT_DIR / "Caderno_15_Redacoes_Prontas_50_Repertorios_CBM_PE.pdf"
DOWNLOADS_PDF = Path("/home/julia/Downloads") / PDF_FILE.name


def esc(s: str) -> str:
    return html.escape(str(s or ""))


def linhas_pautadas_html() -> str:
    rows = []
    for n in range(1, 21):
        extra = ' class="min-line"' if n == 15 else ''
        tag = ' (mín. 15)' if n == 15 else (' (máx. 20)' if n == 20 else '')
        rows.append(f'<div{extra}><span>{n:02d}{tag}</span></div>')
    return '<div class="folha-pautada">' + "".join(rows) + '</div>'


def compilar() -> None:
    r1 = json.loads((PARTES_DIR / "redacoes_prontas_01_05.json").read_text(encoding="utf-8"))
    r2 = json.loads((PARTES_DIR / "redacoes_prontas_06_10.json").read_text(encoding="utf-8"))
    r3 = json.loads((PARTES_DIR / "redacoes_prontas_11_15.json").read_text(encoding="utf-8"))
    apoio_list = json.loads((PARTES_DIR / "apoio_15_redacoes.json").read_text(encoding="utf-8"))
    reps = json.loads((PARTES_DIR / "repertorios_50.json").read_text(encoding="utf-8"))

    apoio_map = {int(a["id"]): a for a in apoio_list}
    redacoes = sorted(r1 + r2 + r3, key=lambda x: int(x["id"]))
    assert len(redacoes) == 15, f"Esperado 15 redações, achado {len(redacoes)}"
    assert len(apoio_map) == 15, f"Esperado 15 textos de apoio, achado {len(apoio_map)}"
    assert sum(len(c["itens"]) for c in reps) == 50, "Esperado 50 repertórios"

    blocos_red = []
    for r in redacoes:
        ap = apoio_map[int(r["id"])]
        passos_html = "".join(
            f'<li><strong>{esc(p.get("passo"))}:</strong> {esc(p.get("orientacao") or p.get("pergunta"))}</li>'
            for p in ap["como_pensar"]
        )
        p_html = "".join(f'<p class="essay-p">{esc(p)}</p>' for p in r["paragrafos"])
        palavras = sum(len(p.split()) for p in r["paragrafos"])
        an = r["analise_banca"]

        # PÁGINA 1 DO TEMA: OFICINA ATIVA (TEXTO DE APOIO + COMO PENSAR + FOLHA 20 LINHAS)
        blocos_red.append(
            f'<section class="page-break">'
            f'<div class="essay-head"><span class="badge">Oficina {r["id"]:02d} • {esc(r["eixo"])} • PENSE E ESCREVA PRIMEIRO</span>'
            f'<h2>{esc(r["titulo"])}</h2>'
            f'<p class="tema"><strong>Tema da Prova:</strong> "{esc(r["frase_tema"])}"</p></div>'
            f'<div class="apoio-box"><h4>Texto de Apoio (Motivador)</h4><p>{esc(ap["texto_apoio"])}</p></div>'
            f'<div class="pensar-box"><h4>Passo a Passo — Como Pensar Lendo Este Tema</h4><ol>{passos_html}</ol></div>'
            f'<div class="rascunho-lbl">Seu Espaço de Treino (15 a 20 linhas — só vire a página depois de escrever ou rascunhar!)</div>'
            f'{linhas_pautadas_html()}'
            f'</section>'
        )

        # PÁGINA 2 DO TEMA: SUGESTÃO COMENTADA & REDAÇÃO MODELO PRONTA
        blocos_red.append(
            f'<section class="page-break">'
            f'<div class="essay-head"><span class="badge badge-green">Sugestão de Resposta • Oficina {r["id"]:02d}</span>'
            f'<h2>O Que Você Poderia Ter Escrito — {esc(r["titulo"])}</h2></div>'
            f'<div class="essay-sheet">{p_html}'
            f'<div class="essay-meta">Extensão calibrada: {palavras} palavras (17 a 20 linhas manuscritas na folha oficial AOCP)</div></div>'
            f'<div class="analise-box">'
            f'<h4>Análise dos 4 Parágrafos (Padrão Instituto AOCP)</h4>'
            f'<div><strong>• Tese central (Introdução):</strong> {esc(an.get("tese"))}</div>'
            f'<div><strong>• Repertórios acionados (Desenvolvimento):</strong> {esc(an.get("repertorios_usados"))}</div>'
            f'<div><strong>• Intervenção em 4 elementos (Conclusão):</strong> {esc(an.get("intervencao"))}</div>'
            f'</div></section>'
        )

    blocos_rep = ['<section class="page-break"><div class="section-banner">Banco de 50 Repertórios Socioculturais Prontos para Encaixar</div>']
    num_rep = 1
    for cat in reps:
        blocos_rep.append(f'<h2 class="cat-title">{esc(cat["categoria"])}</h2>')
        for item in cat["itens"]:
            blocos_rep.append(
                f'<div class="rep-card">'
                f'<div class="rep-head"><strong>{num_rep:02d}. {esc(item["nome"])}</strong> <span class="rep-uso">({esc(item["uso"])})</span></div>'
                f'<div class="rep-frase">"{esc(item["frase_pronta"])}"</div>'
                f'</div>'
            )
            num_rep += 1
    blocos_rep.append("</section>")

    doc_html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <title>Oficina Prática: 15 Redações Guiadas + 50 Repertórios — CBM PE 2027</title>
  <style>
    @page {{ size: A4; margin: 13mm 14mm 14mm 14mm; }}
    * {{ box-sizing: border-box; }}
    body {{ font-family: 'Fira Sans', 'DejaVu Sans', Arial, sans-serif; color: #1c1917; font-size: 9.2pt; line-height: 1.42; margin: 0; }}
    .cover {{
      min-height: 262mm; background: linear-gradient(155deg, #11131a 0%, #3b0764 42%, #7f1d1d 100%);
      color: #fafaf9; padding: 30mm 18mm; border-radius: 6px; display: flex; flex-direction: column; justify-content: space-between;
    }}
    .cover-badge {{ display: inline-block; background: #f59e0b; color: #11131a; font-weight: 800; padding: 6px 14px; border-radius: 999px; font-size: 8.8pt; letter-spacing: 0.06em; text-transform: uppercase; }}
    .cover h1 {{ font-size: 26pt; line-height: 1.12; margin: 18px 0 10px; }}
    .cover h2 {{ font-size: 12pt; font-weight: 400; color: #fde68a; margin: 0 0 22px; }}
    .cover-box {{ background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.22); border-radius: 10px; padding: 16px 20px; }}
    .cover-box ul {{ margin: 8px 0 0 18px; padding: 0; }}
    .cover-box li {{ margin-bottom: 7px; font-size: 9.8pt; }}
    .cover-foot {{ font-size: 8.2pt; color: #d6d3d1; border-top: 1px solid rgba(255,255,255,0.2); padding-top: 12px; }}

    .page-break {{ page-break-before: always; }}
    .section-banner {{ background: #991b1b; color: #fff; padding: 9px 14px; font-size: 12pt; font-weight: 800; border-radius: 6px; margin-bottom: 12px; }}
    .badge {{ display: inline-block; background: #fee2e2; color: #991b1b; font-weight: 800; font-size: 7.8pt; padding: 3px 10px; border-radius: 999px; text-transform: uppercase; }}
    .badge-green {{ background: #dcfce7; color: #166534; }}
    .essay-head h2 {{ margin: 4px 0 4px; font-size: 12.2pt; color: #11131a; }}
    .tema {{ margin: 0 0 8px; font-size: 8.8pt; color: #78350f; background: #fffbeb; border-left: 4px solid #f59e0b; padding: 6px 10px; border-radius: 4px; }}

    .apoio-box {{ background: #f5f5f4; border: 1px solid #d6d3d1; border-radius: 6px; padding: 8px 11px; margin-bottom: 8px; font-size: 8.5pt; }}
    .apoio-box h4, .pensar-box h4 {{ margin: 0 0 4px; font-size: 8.6pt; color: #7f1d1d; text-transform: uppercase; letter-spacing: 0.03em; }}
    .apoio-box p {{ margin: 0; text-align: justify; }}
    .pensar-box {{ background: #eff6ff; border: 1px solid #93c5fd; border-left: 4px solid #2563eb; border-radius: 6px; padding: 8px 11px; margin-bottom: 9px; font-size: 8.4pt; }}
    .pensar-box ol {{ margin: 0; padding-left: 16px; }}
    .pensar-box li {{ margin-bottom: 3px; }}
    .rascunho-lbl {{ font-size: 8.2pt; font-weight: 800; color: #44403c; text-transform: uppercase; margin-bottom: 4px; }}

    .folha-pautada {{ border: 1px solid #a8a29e; border-radius: 6px; padding: 4px 10px; background: #fff; }}
    .folha-pautada div {{ border-bottom: 1px solid #d6d3d1; height: 7.6mm; display: flex; align-items: flex-end; padding-bottom: 1px; }}
    .folha-pautada div:last-child {{ border-bottom: none; }}
    .folha-pautada span {{ font-size: 7pt; color: #a8a29e; font-family: 'Fira Mono', monospace; }}
    .folha-pautada .min-line {{ border-bottom: 1.5px dashed #dc2626; }}
    .folha-pautada .min-line span {{ color: #dc2626; font-weight: 700; }}

    .essay-sheet {{ background: #fafaf9; border: 1.5px solid #d6d3d1; border-radius: 8px; padding: 15px 17px; margin-bottom: 14px; }}
    .essay-p {{ text-indent: 24px; text-align: justify; margin: 0 0 9px; font-size: 10pt; line-height: 1.58; color: #1c1917; }}
    .essay-meta {{ font-size: 8pt; color: #78716c; border-top: 1px dashed #d6d3d1; padding-top: 7px; margin-top: 10px; text-align: right; }}
    .analise-box {{ background: #f0fdf4; border: 1px solid #86efac; border-left: 4px solid #16a34a; border-radius: 6px; padding: 11px 14px; font-size: 8.8pt; }}
    .analise-box h4 {{ margin: 0 0 6px; color: #14532d; font-size: 9.5pt; }}
    .analise-box div {{ margin-bottom: 4px; }}

    .cat-title {{ color: #991b1b; border-bottom: 2px solid #991b1b; padding-bottom: 3px; font-size: 11pt; margin: 14px 0 8px; page-break-after: avoid; }}
    .rep-card {{ border: 1px solid #e7e5e4; border-radius: 6px; padding: 7px 10px; margin-bottom: 6px; page-break-inside: avoid; }}
    .rep-head {{ font-size: 8.8pt; margin-bottom: 3px; color: #11131a; }}
    .rep-uso {{ color: #991b1b; font-weight: 600; font-size: 8.1pt; }}
    .rep-frase {{ font-size: 8.4pt; color: #44403c; font-style: italic; }}
  </style>
</head>
<body>
  <div class="cover">
    <div>
      <span class="cover-badge">Oficina Prática de Redação • Método Ativo (15 a 20 Linhas)</span>
      <h1>15 Oficinas Guiadas de Redação + 50 Repertórios Prontos</h1>
      <h2>Pense Primeiro, Escreva na Folha Pautada e Só Depois Compare com a Redação Modelo — CBM PE 2027</h2>
      <div class="cover-box">
        <strong>100% complementar ao Kit de Simulados (ZERO tema repetido):</strong>
        <ul>
          <li><strong>15 Oficinas Exclusivas no Método Ativo:</strong> cada tema traz Texto de Apoio estilo AOCP + Passo a Passo "Como Pensar" + Folha Pautada de 20 linhas para você praticar primeiro</li>
          <li><strong>Página Seguinte com Gabarito Comentado:</strong> redação modelo calibrada para 15–20 linhas + análise de tese, repertórios e intervenção</li>
          <li><strong>Banco de 50 Repertórios Socioculturais Prontos</strong> (Leis, Pensadores, Marcos Históricos, Dados Oficiais e Cultura) com frases prontas para encaixar em qualquer tema</li>
        </ul>
      </div>
    </div>
    <div class="cover-foot">
      <strong>Norteia Lab Estudos</strong> • Atendimento: contato.norteialab@gmail.com<br/>
      Material educacional autoral e independente para treinamento de redação em concursos públicos, sem vínculo institucional com o CBM PE ou Instituto AOCP.
    </div>
  </div>

  {"".join(blocos_red)}
  {"".join(blocos_rep)}
</body>
</html>
"""
    HTML_FILE.write_text(doc_html, encoding="utf-8")
    subprocess.run([
        "google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--print-to-pdf={PDF_FILE}", "--no-pdf-header-footer",
        HTML_FILE.as_uri()
    ], check=True)
    shutil.copy2(PDF_FILE, DOWNLOADS_PDF)
    print(f"PDF V2 Redação pronto: {PDF_FILE} ({PDF_FILE.stat().st_size / 1024:.1f} KB)")
    print(f"Cópia atualizada em Downloads: {DOWNLOADS_PDF}")


if __name__ == "__main__":
    compilar()
