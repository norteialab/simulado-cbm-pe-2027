#!/usr/bin/env python3
"""
Gerador Automático de Shorts / TikTok / Reels — Preparatório CBM PE 2027
Lê site/questoes.json, cria slides verticais 1080x1920, gera narração neural PT-BR (edge-tts)
e renderiza vídeos MP4 prontos para postar via ffmpeg.
"""

from __future__ import annotations
import asyncio
import json
import subprocess
import sys
import textwrap
from pathlib import Path

# Permite importar edge_tts instalado em projetos-renda/.pylibs
PYLIBS = Path(__file__).resolve().parent.parent / ".pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))

import edge_tts
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
QUESTOES_FILE = BASE_DIR / "site" / "questoes.json"
OUT_DIR = BASE_DIR / "videos_prontos"
TMP_DIR = BASE_DIR / ".tmp_video"

W, H = 1080, 1920
FONT_BOLD = "/usr/share/fonts/truetype/fira-sans/FiraSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/fira-sans/FiraSans-Regular.ttf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def draw_wrapped(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, x: int, y: int, max_chars: int, fill: str, line_gap: int = 12) -> int:
    lines = textwrap.wrap(text, width=max_chars)
    cur_y = y
    for line in lines:
        draw.text((x, cur_y), line, font=font, fill=fill)
        bbox = draw.textbbox((x, cur_y), line, font=font)
        cur_y = bbox[3] + line_gap
    return cur_y


def criar_frame(q: dict, revelar: bool, out_png: Path) -> None:
    img = Image.new("RGB", (W, H), "#0f0c0c")
    draw = ImageDraw.Draw(img)

    # Faixa superior vermelha
    draw.rectangle([0, 0, W, 190], fill="#b91c1c")
    draw.text((64, 52), "DESAFIO CBM PE 2027 • BANCA AOCP", font=get_font(FONT_BOLD, 42), fill="#ffffff")
    draw.text((64, 114), f"{q['bloco'].upper()}  •  {q['disciplina'].upper()}", font=get_font(FONT_REG, 34), fill="#fde68a")

    # Cartão do enunciado
    draw.rounded_rectangle([54, 240, W - 54, 720], radius=28, fill="#1c1616", outline="#3f2d2d", width=3)
    draw_wrapped(draw, q["enunciado"], get_font(FONT_BOLD, 40), 92, 285, max_chars=36, fill="#fafaf9", line_gap=14)

    # Alternativas
    y = 770
    for idx, alt in enumerate(q["alternativas"]):
        fill_bg = "#261f1f"
        outline = "#3f2d2d"
        text_color = "#f5f5f4"
        if revelar and idx == q["correta"]:
            fill_bg = "#14532d"
            outline = "#22c55e"
            text_color = "#dcfce7"
        draw.rounded_rectangle([54, y, W - 54, y + 135], radius=20, fill=fill_bg, outline=outline, width=4)
        draw_wrapped(draw, alt, get_font(FONT_BOLD if (revelar and idx == q["correta"]) else FONT_REG, 31), 84, y + 22, max_chars=46, fill=text_color, line_gap=8)
        y += 155

    # Rodapé CTA / Comentário
    if not revelar:
        draw.rounded_rectangle([54, 1585, W - 54, 1790], radius=24, fill="#451a03", outline="#f59e0b", width=4)
        draw.text((92, 1625), "COMENTE SUA RESPOSTA AGORA!", font=get_font(FONT_BOLD, 44), fill="#fbbf24")
        draw.text((92, 1695), "Você tem 5 segundos antes do gabarito...", font=get_font(FONT_REG, 34), fill="#fef3c7")
    else:
        draw.rounded_rectangle([54, 1565, W - 54, 1845], radius=24, fill="#052e16", outline="#22c55e", width=4)
        draw.text((88, 1592), "GABARITO + BIZU (Simulado grátis na bio)", font=get_font(FONT_BOLD, 34), fill="#4ade80")
        resumo = q["comentario"][:205] + ("..." if len(q["comentario"]) > 205 else "")
        draw_wrapped(draw, resumo, get_font(FONT_REG, 28), 88, 1646, max_chars=50, fill="#ecfdf5", line_gap=8)

    img.save(out_png)


async def gerar_audio(texto: str, out_mp3: Path) -> None:
    comm = edge_tts.Communicate(texto, voice="pt-BR-AntonioNeural", rate="+8%")
    await comm.save(str(out_mp3))


def duracao_audio(mp3_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(mp3_path)
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return max(2.0, float(out))


async def gerar_video_questao(q: dict) -> Path:
    qid = q["id"]
    img_q = TMP_DIR / f"q{qid}_pergunta.png"
    img_r = TMP_DIR / f"q{qid}_resposta.png"
    aud_q = TMP_DIR / f"q{qid}_pergunta.mp3"
    aud_r = TMP_DIR / f"q{qid}_resposta.mp3"
    seg_q = TMP_DIR / f"q{qid}_seg1.mp4"
    seg_r = TMP_DIR / f"q{qid}_seg2.mp4"
    out_mp4 = OUT_DIR / f"short_cbmpe_q{qid:02d}_{q['disciplina'].lower().replace(' ', '_')}.mp4"

    criar_frame(q, revelar=False, out_png=img_q)
    criar_frame(q, revelar=True, out_png=img_r)

    letra = q["alternativas"][q["correta"]][0]
    texto_p = f"Questão estilo banca A O C P para o concurso do Corpo de Bombeiros de Pernambuco. {q['enunciado']} Pausa o vídeo e comenta a letra correta!"
    texto_r = f"A resposta correta é a letra {letra}. {q['comentario']} Quer fazer o simulado completo grátis com a regra dos três blocos? Link na bio!"

    await gerar_audio(texto_p, aud_q)
    await gerar_audio(texto_r, aud_r)

    d1 = duracao_audio(aud_q) + 2.5
    d2 = duracao_audio(aud_r) + 1.0

    for img, aud, dur, seg in [(img_q, aud_q, d1, seg_q), (img_r, aud_r, d2, seg_r)]:
        subprocess.run([
            "ffmpeg", "-y", "-loop", "1", "-i", str(img), "-i", str(aud),
            "-c:v", "libx264", "-tune", "stillimage", "-t", f"{dur:.2f}",
            "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "128k",
            str(seg)
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    concat_txt = TMP_DIR / f"q{qid}_list.txt"
    concat_txt.write_text(f"file '{seg_q.name}'\nfile '{seg_r.name}'\n", encoding="utf-8")

    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", str(out_mp4)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    questoes = json.loads(QUESTOES_FILE.read_text(encoding="utf-8"))

    # Gera 7 vídeos (1 semana inteira de postagens diárias cobrindo 7 disciplinas diferentes)
    selecionadas = [q for q in questoes if q["id"] in (1, 4, 8, 9, 12, 14, 17, 21)][:7]
    legendas = []

    for q in selecionadas:
        out_check = OUT_DIR / f"short_cbmpe_q{q['id']:02d}_{q['disciplina'].lower().replace(' ', '_')}.mp4"
        if out_check.exists():
            mp4 = out_check
            print(f"Vídeo já existe (pulando): {mp4.name}")
        else:
            mp4 = await gerar_video_questao(q)
            print(f"Vídeo pronto: {mp4.name}")
        legendas.append(
            f"=== {mp4.name} ===\n"
            f"Título: Você acertaria essa do CBM PE 2027? ({q['disciplina']}) 🚒🔥\n"
            f"Descrição: Treine grátis no Simulado Tático CBM PE (regra dos 3 blocos da banca AOCP) — link na bio!\n"
            f"Hashtags: #cbmpe #bombeiromilitar #concursobombeiro #institutoaocp #concursopublico #pernambuco\n"
        )

    (OUT_DIR / "legendas_e_hashtags.txt").write_text("\n".join(legendas), encoding="utf-8")
    print("Legendas salvas em videos_prontos/legendas_e_hashtags.txt")


if __name__ == "__main__":
    asyncio.run(main())
