#!/usr/bin/env python3
"""Gera mídias a partir de uma lista JSON ou de um objeto com a chave pecas."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "media/raw"
READY = ROOT / "media/ready"
WIDTH, HEIGHT, FPS, DURATION = 1080, 1920, 30, 25
CUES = (0, 3, 8, 17, 22, DURATION)
FONT = "DejaVuSans-Bold.ttf"
GOLD = "#FFD575"
RED = "#E94852"
WHITE = "#FFF9F0"
MODOS = {
    "amplo": (
        "NORTEIA LAB • CONCURSOS & TAF",
        "Link na bio/descrição: Simulado gratuito, edital 24h/7d/30d e guia TAF",
    ),
    "cbmpe": (
        "CBM PE 2027 • INSTITUTO AOCP",
        "Link na bio/descrição: Simulado gratuito dos 3 blocos + Edital 24h/7d/30d",
    ),
}


def ffmpeg(*args: str) -> None:
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args],
        check=True,
    )


def probe(path: Path) -> dict:
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        text=True,
    ))


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, face: ImageFont.FreeTypeFont,
         max_width: int) -> str:
    lines = []
    for paragraph in text.splitlines():
        current = ""
        for word in paragraph.split():
            candidate = f"{current} {word}" if current else word
            if current and draw.textlength(candidate, font=face) > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        lines.append(current)
    return "\n".join(lines)


def overlay(path: Path, copy: str, index: int, badge: str) -> None:
    image = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    badge_font = font(27)
    half_badge = draw.textlength(badge, font=badge_font) / 2 + 28
    draw.rounded_rectangle(
        (540 - half_badge, 176, 540 + half_badge, 236), 30, fill=(14, 13, 17, 214),
    )
    draw.text((540, 206), badge, font=badge_font, anchor="mm", fill=GOLD)

    hook = index == 0
    cta = index == 4
    center_y = 875 if hook else 1200
    left, right, padding = 80, 960, 42
    spacing = 14
    for size in range(76 if hook else 58, 35, -1):
        face = font(size)
        wrapped = wrap(draw, copy, face, right - left - 2 * padding - 8)
        x0, y0, x1, y1 = draw.multiline_textbbox(
            (0, 0), wrapped, font=face, spacing=spacing, align="center",
        )
        if x1 - x0 <= right - left - 2 * padding and y1 - y0 <= 490:
            break
    else:
        raise ValueError(f"Texto fora da área segura: {copy}")

    half_height = (y1 - y0) / 2 + 54
    top, bottom = center_y - half_height, center_y + half_height
    draw.rounded_rectangle(
        (left, top, right, bottom), radius=36,
        fill=(37, 13, 22, 242) if cta else (13, 13, 18, 230),
        outline=GOLD if cta else (255, 218, 156, 110), width=4 if cta else 2,
    )
    draw.rounded_rectangle((488, top - 5, 552, top + 5), 5, fill=RED if hook or cta else GOLD)
    draw.multiline_text(
        (left + (right - left - x1 - x0) / 2, center_y - (y1 + y0) / 2),
        wrapped, font=face, spacing=spacing, align="center", fill=GOLD if cta else WHITE,
    )
    image.save(path)


def edge_command() -> list[str] | None:
    local_libs = ROOT / ".pylibs"
    if local_libs.is_dir():
        sys.path.append(str(local_libs))
    if importlib.util.find_spec("edge_tts"):
        return [
            sys.executable, "-c",
            "import runpy, sys; sys.path.append(sys.argv.pop(1)); "
            "runpy.run_module('edge_tts', run_name='__main__', alter_sys=True)",
            str(local_libs),
        ]
    executable = shutil.which("edge-tts")
    return [executable] if executable else None


def narrate(command: list[str], copy: tuple[str, ...], directory: Path) -> list[Path]:
    clips = []
    for index, line in enumerate(copy):
        clip = directory / f"voz_{index}.mp3"
        subprocess.run(
            [*command, "--voice", "pt-BR-AntonioNeural", "--rate=+10%",
             "--text", line, "--write-media", str(clip)],
            check=True, timeout=20, capture_output=True,
        )
        clips.append(clip)
    return clips


def audio_graph(ambient_index: int, clips: list[Path]) -> str:
    filters = [
        f"[{ambient_index}:a]afade=d=0.25,afade=t=out:st=24.65:d=0.35[ambiente]"
    ]
    if not clips:
        return filters[0].replace("[ambiente]", "[audio]")
    for index, (clip, start, end) in enumerate(zip(clips, CUES, CUES[1:])):
        length = float(probe(clip)["format"]["duration"])
        tempo = max(1.0, length / (end - start - 0.18))
        stages = []
        while tempo > 2:
            stages.append("atempo=2")
            tempo /= 2
        stages.append(f"atempo={tempo:.6f}")
        filters.append(
            f"[{ambient_index + index + 1}:a]{','.join(stages)},"
            f"volume=1.3,adelay={start * 1000 + 80}:all=1[voz{index}]"
        )
    inputs = "[ambiente]" + "".join(f"[voz{index}]" for index in range(len(clips)))
    filters.append(f"{inputs}amix=inputs={len(clips) + 1}:normalize=0,alimiter=limit=0.9[audio]")
    return ";".join(filters)


def render_video(source: Path, target: Path, captions: list[str],
                 badge: str, cta: str, command: list[str] | None) -> list[str] | None:
    with TemporaryDirectory(prefix=".fabrica_", dir=READY) as temp:
        directory = Path(temp)
        playlist = ["ffconcat version 1.0"]
        for index, (caption, start, end) in enumerate(zip((*captions, cta), CUES, CUES[1:])):
            name = f"card_{index}.png"
            overlay(directory / name, caption, index, badge)
            playlist.extend((f"file {name}", f"duration {end - start}"))
        sequence = directory / "cards.ffconcat"
        sequence.write_text("\n".join(playlist) + "\n", encoding="utf-8")

        clips = []
        if command:
            try:
                clips = narrate(command, (*captions, "Simulado e edital no link da bio."), directory)
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Edge TTS indisponível ({type(error).__name__}). Usando trilha ambiente.", flush=True)
                command = None

        # Pulso sintetizado de baixo volume, sem falas ou dados do áudio original.
        level = 0.022 if clips else 0.065
        ambient = (
            f"aevalsrc={level}*(0.72+0.28*cos(2*PI*1.2*t))*"
            f"(0.75*sin(2*PI*110*t)+0.25*sin(2*PI*165*t)):s=48000:d={DURATION}"
        )
        args = [
            "-stream_loop", "-1", "-i", str(source),
            "-f", "concat", "-i", str(sequence),
            "-f", "lavfi", "-i", ambient,
        ]
        for clip in clips:
            args.extend(("-i", str(clip)))
        graph = (
            f"[0:v]scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
            f"crop={WIDTH}:{HEIGHT},fps={FPS},setsar=1[base];"
            "[base][1:v]overlay=eof_action=repeat[video];" + audio_graph(2, clips)
        )
        staged = directory / target.name
        ffmpeg(
            *args, "-filter_complex_threads", "3", "-filter_complex", graph,
            "-map", "[video]", "-map", "[audio]", "-map_metadata", "-1",
            "-t", str(DURATION), "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "19", "-pix_fmt", "yuv420p", "-threads", "4",
            "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-ar", "48000",
            "-movflags", "+faststart", str(staged),
        )
        validate(staged)
        staged.replace(target)
        sound = "narração PT-BR e pulso" if clips else "trilha ambiente sintetizada"
        print(f"{target.name} | 1080×1920 | 30 fps | 25 s | {target.stat().st_size:,} bytes | {sound}", flush=True)
    return command


def validate(path: Path) -> None:
    info = probe(path)
    video = next((stream for stream in info["streams"] if stream["codec_type"] == "video"), {})
    audio = next((stream for stream in info["streams"] if stream["codec_type"] == "audio"), {})
    if not (
        video.get("codec_name") == "h264"
        and (video.get("width"), video.get("height")) == (WIDTH, HEIGHT)
        and Fraction(video["avg_frame_rate"]) == FPS
        and int(video["nb_frames"]) == DURATION * FPS
        and audio.get("codec_name") == "aac"
        and abs(float(audio["duration"]) - DURATION) <= 1 / FPS
        and abs(float(info["format"]["duration"]) - DURATION) <= 1 / FPS
    ):
        raise ValueError(f"MP4 fora das especificações: {path.name}")


def textos(value: object, field: str, *, count: int | None = None) -> list[str]:
    if not isinstance(value, list) or not value or any(
        not isinstance(item, str) or not item.strip() for item in value
    ) or (count is not None and len(value) != count):
        quantity = f"{count} textos" if count is not None else "textos"
        raise ValueError(f"{field} deve ser uma lista com {quantity} não vazios.")
    return [item.strip() for item in value]


def load_plan(path: Path, kind: str) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    entries = data.get("pecas") if isinstance(data, dict) else data
    if not isinstance(entries, list) or not entries:
        raise ValueError("Informe uma lista de peças ou um objeto com a lista pecas.")
    plan = []
    targets = set()
    for number, entry in enumerate(entries, 1):
        try:
            if not isinstance(entry, dict) or entry.get("tipo") not in ("video", "carrossel", "pin"):
                raise ValueError("tipo deve ser video, carrossel ou pin.")
            if entry["tipo"] != kind:
                continue
            if entry.get("modo") not in MODOS:
                raise ValueError("modo deve ser amplo ou cbmpe.")
            output = entry.get("saida")
            if not isinstance(output, str) or not output.strip() or output in (".", "..") or Path(output).name != output:
                raise ValueError("saida deve ser um nome simples em media/ready/.")
            suffix = {"video": ".mp4", "carrossel": "", "pin": ".png"}[kind]
            if Path(output).suffix.lower() != suffix:
                raise ValueError(f"Use saída {suffix or 'sem extensão para o diretório do carrossel'}.")
            target = READY / output
            if target in targets:
                raise ValueError(f"Saída repetida: {output}")
            targets.add(target)
            badge, default_cta = MODOS[entry["modo"]]
            cta = entry.get("cta", default_cta)
            if not isinstance(cta, str) or not cta.strip():
                raise ValueError("cta deve ser um texto não vazio.")
            item = dict(target=target, badge=badge, cta=cta, modo=entry["modo"])
            if kind == "video":
                broll = entry.get("broll")
                if not isinstance(broll, str) or not broll.strip() or Path(broll).is_absolute():
                    raise ValueError("broll deve ser um caminho relativo a media/raw/.")
                source = (RAW / broll).resolve()
                if not source.is_relative_to(RAW.resolve()) or not source.is_file():
                    raise ValueError(f"B-roll ausente ou fora de media/raw/: {broll}")
                item.update(source=source, captions=textos(entry.get("legendas"), "legendas", count=4))
            elif kind == "carrossel":
                slides = entry.get("slides")
                if not isinstance(slides, list) or not slides:
                    raise ValueError("slides deve ser uma lista não vazia.")
                item["slides"] = [read_art(slide) for slide in slides]
            else:
                item["slides"] = [read_art(entry)]
            plan.append(item)
        except (ValueError, TypeError) as error:
            raise ValueError(f"Peça {number}: {error}") from error
    if not plan:
        raise ValueError(f"Nenhuma peça do tipo {kind}.")
    return plan


def read_art(entry: object) -> tuple[str, list[str]]:
    if not isinstance(entry, dict) or not isinstance(entry.get("titulo"), str) or not entry["titulo"].strip():
        raise ValueError("Cada arte precisa de titulo não vazio.")
    bullets = entry.get("bullets", [])
    return entry["titulo"].strip(), textos(bullets, "bullets") if bullets != [] else []


def art_text(draw, text, box, size, color):
    left, top, right, bottom = box
    for point in range(size, 17, -1):
        face = font(point)
        wrapped = wrap(draw, text, face, right - left)
        spacing = max(5, point // 4)
        x0, y0, x1, y1 = draw.multiline_textbbox((0, 0), wrapped, font=face, spacing=spacing)
        if x1 - x0 <= right - left and y1 - y0 <= bottom - top:
            draw.multiline_text((left - x0, top - y0), wrapped, font=face, spacing=spacing, fill=color)
            return
    raise ValueError(f"Texto excede a área da arte: {text}")


def render_art(kind: str, target: Path, badge: str, cta: str, slides: list) -> None:
    width, height = (1080, 1350) if kind == "carrossel" else (1000, 1500)
    with TemporaryDirectory(prefix=".fabrica_", dir=READY) as temp:
        staged = Path(temp)
        for index, (title, bullets) in enumerate(slides, 1):
            image = Image.new("RGB", (width, height), "#0f1117")
            draw = ImageDraw.Draw(image)
            draw.rectangle((0, 0, width, 11), fill=RED)
            draw.rectangle((0, 0, 220, 11), fill=GOLD)
            draw.rounded_rectangle((64, 72, width - 64, 145), radius=16, fill="#181b24")
            art_text(draw, badge, (86, 94, width - 86, 130), 25, GOLD)
            art_text(draw, title, (72, 203, width - 72, 505), 82, WHITE)
            if bullets:
                draw.rounded_rectangle((64, 525, width - 64, height - 280), radius=26, fill="#181b24")
                art_text(draw, "\n\n".join(f"• {bullet}" for bullet in bullets),
                         (102, 561, width - 102, height - 306), 42, WHITE)
            draw.line((72, height - 234, width - 72, height - 234), fill=GOLD, width=3)
            art_text(draw, cta, (72, height - 198, width - 72, height - 78), 34, GOLD)
            if kind == "carrossel":
                draw.text((width - 72, height - 60), f"{index}/{len(slides)}", font=font(24), fill=WHITE, anchor="ra")
            name = f"slide_{index:02d}.png" if kind == "carrossel" else target.name
            image.save(staged / name)
        if kind == "carrossel":
            target.mkdir(exist_ok=True)
            stale = set(target.glob("slide_[0-9]*.png")) - {target / path.name for path in staged.iterdir()}
            if stale:
                raise ValueError(f"Há slides excedentes em {target.name}. Escolha outra saída.")
            for path in staged.iterdir():
                path.replace(target / path.name)
        else:
            (staged / target.name).replace(target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="tipo", required=True)
    for kind, schema in (
        ("video", "broll relativo a media/raw/ e legendas com 4 textos"),
        ("carrossel", "slides com titulo e bullets opcionais"),
        ("pin", "titulo e bullets opcionais"),
    ):
        command = commands.add_parser(kind, description=f"Peça JSON com tipo, modo, saida, cta opcional e {schema}.")
        command.add_argument("--lote", type=Path, required=True)
        command.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        plan = load_plan(args.lote, args.tipo)
        for item in plan:
            detail = (
                f"{item['source'].relative_to(RAW.resolve())} | 1080×1920, 30 fps, 25 s"
                if args.tipo == "video"
                else f"{len(item['slides'])} PNG(s) | " + ("1080×1350" if args.tipo == "carrossel" else "1000×1500")
            )
            print(f"{item['modo']} | {item['target'].relative_to(ROOT)} | {detail}", flush=True)
        if args.dry_run:
            return

        global Image, ImageDraw, ImageFont
        from PIL import Image, ImageDraw, ImageFont

        command = None
        if args.tipo == "video":
            for tool in ("ffmpeg", "ffprobe"):
                if not shutil.which(tool):
                    raise ValueError(f"Instale {tool} e disponibilize o executável no PATH.")
            command = edge_command()
        READY.mkdir(parents=True, exist_ok=True)
        for item in plan:
            item.pop("modo")
            if args.tipo == "video":
                command = render_video(**item, command=command)
            else:
                render_art(args.tipo, **item)
    except ImportError as error:
        parser.exit(1, f"Instale Pillow: python3 -m pip install Pillow ({error})\n")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Erro: {error}\n")


if __name__ == "__main__":
    main()
