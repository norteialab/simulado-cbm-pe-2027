#!/usr/bin/env python3
"""
Gerador Automático de Vídeos Motivacionais Diários — Contagem Regressiva CBM PE 2027 (77 dias)
Usa imagens cinematográficas geradas por IA (sem rostos/brasões — zero risco de direito de imagem),
narração neural em português (edge-tts) e renderização 1080x1920 com zoom suave (Ken Burns) via ffmpeg.

Uso:
  python3 gerar_motivacionais.py                 # Gera os 7 primeiros dias (Semana 1: dias 1 a 7)
  python3 gerar_motivacionais.py --inicio 8 --fim 14   # Gera Semana 2
  python3 gerar_motivacionais.py --todos         # Gera todos os 77 dias
"""

from __future__ import annotations
import argparse
import asyncio
import json
import subprocess
import sys
import textwrap
from pathlib import Path

PYLIBS = Path(__file__).resolve().parent.parent / ".pylibs"
if PYLIBS.exists():
    sys.path.insert(0, str(PYLIBS))

import edge_tts
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ROTEIROS_FILE = BASE_DIR / "roteiros_77_dias.json"
ASSETS_DIR = BASE_DIR / "assets_motivacionais"
OUT_DIR = BASE_DIR / "videos_motivacionais"
TMP_DIR = BASE_DIR / ".tmp_motiv"

W, H = 1080, 1920
FONT_BOLD = "/usr/share/fonts/truetype/fira-sans/FiraSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/fira-sans/FiraSans-Regular.ttf"
if not Path(FONT_BOLD).exists():
    FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def get_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def listar_bgs() -> list[Path]:
    imgs = sorted([p for p in ASSETS_DIR.glob("*") if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp")])
    return imgs


def criar_overlay_png(item: dict, out_png: Path) -> None:
    """Cria camada PNG transparente (RGBA) com tarja de contagem regressiva, frase central e meta do dia."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Vinheta/escurecimento para leitura perfeita sobre qualquer fundo cinematográfico
    draw.rectangle([0, 0, W, H], fill=(8, 10, 14, 125))
    draw.rectangle([0, 0, W, 380], fill=(8, 10, 14, 150))
    draw.rectangle([0, 1380, W, H], fill=(8, 10, 14, 175))

    # Pílula superior vermelha com contagem regressiva
    draw.rounded_rectangle([90, 150, W - 90, 250], radius=50, fill=(220, 38, 38, 240))
    gancho = item["gancho_topo"].upper()
    f_top = get_font(FONT_BOLD, 40)
    bbox = draw.textbbox((0, 0), gancho, font=f_top)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, 176), gancho, font=f_top, fill=(255, 255, 255, 255))

    # Data sugerida discreta
    f_sub = get_font(FONT_REG, 32)
    sub_txt = f"Reta Final CBM PE 2027 • {item['data_sugerida']}"
    sb = draw.textbbox((0, 0), sub_txt, font=f_sub)
    draw.text(((W - (sb[2] - sb[0])) // 2, 278), sub_txt, font=f_sub, fill=(253, 230, 138, 240))

    # Frase central de impacto
    f_main = get_font(FONT_BOLD, 64)
    lines = textwrap.wrap(item["titulo_tela"], width=22)
    total_h = len(lines) * 82
    y = (H - total_h) // 2 - 40
    for line in lines:
        lb = draw.textbbox((0, 0), line, font=f_main)
        lw = lb[2] - lb[0]
        # Sombra suave
        draw.text(((W - lw) // 2 + 4, y + 4), line, font=f_main, fill=(0, 0, 0, 210))
        draw.text(((W - lw) // 2, y), line, font=f_main, fill=(255, 255, 255, 255))
        y += 82

    # Cartão inferior de meta do dia + CTA
    draw.rounded_rectangle([70, 1450, W - 70, 1740], radius=28, fill=(22, 25, 34, 225), outline=(245, 158, 11, 230), width=4)
    f_meta_lbl = get_font(FONT_BOLD, 32)
    draw.text((112, 1488), "MISSÃO DO DIA:", font=f_meta_lbl, fill=(251, 191, 36, 255))
    f_meta = get_font(FONT_REG, 36)
    my = 1540
    for line in textwrap.wrap(item["dica_rodape"], width=36)[:2]:
        draw.text((112, my), line, font=f_meta, fill=(243, 244, 246, 255))
        my += 46
    f_cta = get_font(FONT_BOLD, 30)
    draw.text((112, 1664), "Simulado grátis + Checklist de Revisão na bio!", font=f_cta, fill=(134, 239, 172, 255))

    img.save(out_png)


async def gerar_audio(texto: str, out_mp3: Path, voz: str) -> None:
    comm = edge_tts.Communicate(texto, voice=voz, rate="+6%")
    await comm.save(str(out_mp3))


def duracao_audio(mp3_path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(mp3_path)],
        text=True,
    ).strip()
    return max(4.0, float(out))


def preparar_fundo(bg_path: Path, out_jpg: Path) -> None:
    """Ajusta imagem de fundo para 1080x1920 com crop central limpo."""
    im = Image.open(bg_path).convert("RGB")
    target_ratio = W / H
    cur_ratio = im.width / im.height
    if cur_ratio > target_ratio:
        new_w = int(im.height * target_ratio)
        left = (im.width - new_w) // 2
        im = im.crop((left, 0, left + new_w, im.height))
    else:
        new_h = int(im.width / target_ratio)
        top = (im.height - new_h) // 2
        im = im.crop((0, top, im.width, top + new_h))
    im = im.resize((W, H), Image.Resampling.LANCZOS)
    im.save(out_jpg, quality=92)


async def render_dia(item: dict, bgs: list[Path]) -> Path:
    dia = item["dia_numero"]
    faltam = item["dias_restantes"]
    out_mp4 = OUT_DIR / f"dia_{dia:02d}_faltam_{faltam:02d}_dias.mp4"

    overlay_png = TMP_DIR / f"dia_{dia:02d}_overlay.png"
    bg_jpg = TMP_DIR / f"dia_{dia:02d}_bg.jpg"
    aud_mp3 = TMP_DIR / f"dia_{dia:02d}_voz.mp3"

    criar_overlay_png(item, overlay_png)
    bg_src = bgs[item.get("bg_index", 0) % len(bgs)]
    preparar_fundo(bg_src, bg_jpg)

    # Alterna voz masculina e feminina para dinamismo no feed
    voz = "pt-BR-AntonioNeural" if dia % 2 == 1 else "pt-BR-FranciscaNeural"
    await gerar_audio(item["texto_narracao"], aud_mp3, voz)

    dur = duracao_audio(aud_mp3) + 1.2
    frames = int(dur * 30)

    # Ken Burns zoom lento (1.0 -> 1.08) + camada de texto nítida por cima
    filter_complex = (
        f"[0:v]scale=1200:2133,"
        f"zoompan=z='min(zoom+0.00045,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30[bg];"
        f"[bg][1:v]overlay=0:0:format=auto[v]"
    )

    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(bg_jpg),
        "-i", str(overlay_png),
        "-i", str(aud_mp3),
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "2:a",
        "-t", f"{dur:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        str(out_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_mp4


async def main() -> None:
    parser = argparse.ArgumentParser(description="Gera vídeos motivacionais diários CBM PE 2027.")
    parser.add_argument("--inicio", type=int, default=1, help="Dia inicial (1 a 77)")
    parser.add_argument("--fim", type=int, default=7, help="Dia final (1 a 77)")
    parser.add_argument("--todos", action="store_true", help="Gera todos os 77 dias")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    bgs = listar_bgs()
    if not bgs:
        raise FileNotFoundError(f"Nenhuma imagem encontrada em {ASSETS_DIR}")

    roteiros = json.loads(ROTEIROS_FILE.read_text(encoding="utf-8"))
    if args.todos:
        lote = roteiros
    else:
        lote = [r for r in roteiros if args.inicio <= r["dia_numero"] <= args.fim]

    legendas = []
    for item in lote:
        mp4 = await render_dia(item, bgs)
        print(f"Motivacional pronto: {mp4.name}")
        legendas.append(f"=== {mp4.name} ({item['data_sugerida']}) ===\n{item['legenda_post']}\n")

    leg_file = OUT_DIR / f"legendas_dias_{lote[0]['dia_numero']:02d}_a_{lote[-1]['dia_numero']:02d}.txt"
    leg_file.write_text("\n".join(legendas), encoding="utf-8")
    print(f"Legendas salvas em {leg_file}")


if __name__ == "__main__":
    asyncio.run(main())
