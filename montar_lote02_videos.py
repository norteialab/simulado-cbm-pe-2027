#!/usr/bin/env python3
"""Monta e valida as quatro peças verticais do lote 02."""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "media/raw"
READY = ROOT / "media/ready"
WIDTH, HEIGHT, FPS, DURATION = 1080, 1920, 30, 25
CUES = (0, 3, 8, 17, 22, DURATION)
FONT = "DejaVuSans-Bold.ttf"
BADGE = "CBM PE 2027 • INSTITUTO AOCP"
CTA = "Link na bio/descrição:\nSimulado gratuito\ndos 3 blocos\n+ Edital 24h/7d/30d"
GOLD = "#FFD575"
RED = "#E94852"
WHITE = "#FFF9F0"

# As legendas condensam as falas para manter a leitura nas janelas solicitadas.
VIDEOS = (
    (
        "trend_01_pov_despertador.mp4", "2026-12-24_trend_pov_5h.mp4",
        (
            "POV: você acordou às 5h enquanto todo mundo dorme.",
            "Acordar cedo é romantismo de concurseiro? Não é.",
            "Às 5h, sem notificações nem desculpas. Só você, o caderno e os 3 blocos do CBM PE 2027.",
            "Constância em silêncio constrói base. A prova define o resto.",
        ),
        "POV: cinco da manhã e todo mundo dorme.",
    ),
    (
        "trend_02_capivara_taf.mp4", "2026-12-25_trend_humor_taf.mp4",
        (
            "TAF: expectativa vs. realidade no 1º dia de barra fixa",
            "Na minha cabeça, eu ia voar na barra e fechar a corrida no ritmo do edital.",
            "Na prática, o antebraço pede arrego na segunda repetição. O pulmão pergunta o que você fez no domingo.",
            "Treino físico junto com a teoria. Respeite a recuperação e a progressão.",
        ),
        "Barra fixa no TAF: expectativa e realidade.",
    ),
    (
        "broll_04_mesa_noturna.mp4", "2026-12-26_trend_3_mitos_edital.mp4",
        (
            "3 mitos sobre o Edital CBM PE 2027",
            "Mito 1: «Dá pra compensar um bloco fraco.»\nVerdade: confira a regra dos 3 blocos no edital.",
            "Mito 2: «Redação de 15–20 linhas é só encher espaço.»\nVerdade: espaço curto exige síntese. Siga os critérios da banca.",
            "Mito 3: «Deixo o TAF pro pós-edital.»\nVerdade: a adaptação leva meses. Confira o edital.",
        ),
        "Três mitos sobre o edital.",
    ),
    (
        "broll_05_cronometro_pressao.mp4", "2026-12-27_trend_erro_silencioso_aocp.mp4",
        (
            "O erro silencioso na AOCP não é falta de estudo",
            "Caçar a alternativa «bonita» sem checar restrições, exceções e palavras absolutas.",
            "Parece que faltou conteúdo. O ponto se perdeu na leitura do enunciado e na gestão do tempo.",
            "Anote cada tipo de pegadinha no caderno de erros. Vale mais que reler PDF.",
        ),
        "O erro silencioso nas provas do Instituto AOCP.",
    ),
)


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


def overlay(path: Path, copy: str, index: int) -> None:
    image = Image.new("RGBA", (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(image)
    badge_font = font(27)
    half_badge = draw.textlength(BADGE, font=badge_font) / 2 + 28
    draw.rounded_rectangle(
        (540 - half_badge, 176, 540 + half_badge, 236), 30, fill=(14, 13, 17, 214),
    )
    draw.text((540, 206), BADGE, font=badge_font, anchor="mm", fill=GOLD)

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


def make_loop(source: Path, target: Path) -> None:
    video = next(stream for stream in probe(source)["streams"] if stream["codec_type"] == "video")
    length = float(video["duration"])
    fade = 0.4
    # O fim do ciclo dissolve nos primeiros quadros. O próximo ciclo começa
    # logo após esses quadros para continuar o movimento na emenda.
    graph = (
        f"[0:v]fps={FPS},format=yuv420p,setsar=1,split[full][head];"
        f"[head]trim=duration={fade},setpts=PTS-STARTPTS[start];"
        f"[full][start]xfade=duration={fade}:offset={length - fade:.6f},"
        f"trim=start={fade}:end={length},setpts=PTS-STARTPTS[loop]"
    )
    ffmpeg("-i", str(source), "-filter_complex_threads", "2", "-filter_complex", graph,
           "-map", "[loop]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
           "-pix_fmt", "yuv420p", str(target))


def edge_command() -> list[str] | None:
    local_libs = ROOT.parent / ".pylibs"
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


def render(source: Path, target: Path, captions: tuple[str, ...],
           spoken_hook: str, command: list[str] | None) -> list[str] | None:
    with TemporaryDirectory(prefix=".lote02_", dir=READY) as temp:
        directory = Path(temp)
        loop = directory / "loop.mp4"
        make_loop(source, loop)
        playlist = ["ffconcat version 1.0"]
        for index, (caption, start, end) in enumerate(zip((*captions, CTA), CUES, CUES[1:])):
            name = f"card_{index}.png"
            overlay(directory / name, caption, index)
            playlist.extend((f"file {name}", f"duration {end - start}"))
        sequence = directory / "cards.ffconcat"
        sequence.write_text("\n".join(playlist) + "\n", encoding="utf-8")

        clips = []
        if command:
            try:
                spoken = (spoken_hook, *captions[1:], "Simulado e edital no link da bio.")
                clips = narrate(command, spoken, directory)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
                print(f"Edge TTS indisponível ({type(error).__name__}). Usando trilha ambiente.", flush=True)
                command = None

        # Pulso sintetizado de baixo volume, sem falas ou dados do áudio original.
        level = 0.022 if clips else 0.065
        ambient = (
            f"aevalsrc={level}*(0.72+0.28*cos(2*PI*1.2*t))*"
            f"(0.75*sin(2*PI*110*t)+0.25*sin(2*PI*165*t)):s=48000:d={DURATION}"
        )
        args = [
            "-stream_loop", "-1", "-i", str(loop),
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
        and path.stat().st_size > 500 * 1024
    ):
        raise ValueError(f"MP4 fora das especificações: {path.name}")


def main() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"Instale {tool} e disponibilize o executável no PATH.")
    for source, *_ in VIDEOS:
        if not (RAW / source).is_file():
            raise SystemExit(f"B-roll ausente: {RAW / source}")
    READY.mkdir(parents=True, exist_ok=True)
    command = edge_command()
    for source, output, captions, spoken_hook in VIDEOS:
        print(f"Montando {output}", flush=True)
        command = render(RAW / source, READY / output, captions, spoken_hook, command)


if __name__ == "__main__":
    main()
