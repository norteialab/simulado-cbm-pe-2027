#!/usr/bin/env python3
"""Gera o carrossel e o pin do lote 02. Execute com python3 e Pillow instalado."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

READY = Path(__file__).resolve().parent / "media" / "ready"
CARROSSEL = READY / "carrossel_lote02"
SOCIAL = "Norteia Lab  •  @norteiabombeiros"
SELO = "CBM PE 2027  •  INSTITUTO AOCP"
OFERTA = "Simulado gratuito dos 3 blocos + Edital 24h/7d/30d"

DARK = "#0f1117"
PANEL = "#181b24"
BORDER = "#3a4150"
WHITE = "#f7f5f1"
MUTED = "#c6cbd6"
RED = "#dc2626"
GOLD = "#f59e0b"
PAPER = "#faf8f5"
INK = "#11131a"


@dataclass(frozen=True)
class Slide:
    numero: int
    arquivo: str
    titulo: str
    bullets: tuple[str, ...]


SLIDES = (
    Slide(2, "slide_02_blocos.png", "DIAGNÓSTICO\nDOS 3 BLOCOS", (
        "Resolva uma amostra de questões de cada bloco.",
        "Compare os acertos por bloco.",
        "Dê prioridade ao bloco com menor aproveitamento.",
    )),
    Slide(3, "slide_03_questoes.png", "QUESTÕES AOCP\nTODO DIA", (
        "Resolva um bloco de questões do Instituto AOCP por dia.",
        "Corrija o bloco e anote por que errou.",
    )),
    Slide(4, "slide_04_redacao.png", "TREINO DE\nREDAÇÃO", (
        "Escreva um texto de 15–20 linhas.",
        "Revise a estrutura e confira se o texto responde ao tema.",
    )),
    Slide(5, "slide_05_taf.png", "BASE PARA\nO TAF", (
        "Trabalhe a base de corrida e pratique a barra.",
        "Aumente a carga aos poucos e reserve tempo para recuperar.",
    )),
)

REVISOES = (
    ("24 HORAS", "#f8d47c", INK,
     "Refazer 5–10 questões do tema + anotar 1 gatilho de erro."),
    ("7 DIAS", "#ae2026", "#ffffff",
     "Bloco misto curto (Instituto AOCP) + revisão relâmpago de lei/fórmula."),
    ("30 DIAS", "#292f40", "#ffffff",
     "Simulado fatiado + checagem de pontos recorrentes no caderno de erros."),
)


@lru_cache(maxsize=None)
def fonte(tamanho, negrito):
    sufixo = "-Bold" if negrito else ""
    for nome in (f"DejaVuSans{sufixo}.ttf",
                 f"LiberationSans-{'Bold' if negrito else 'Regular'}.ttf"):
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    raise RuntimeError("Instale a fonte TrueType DejaVu Sans ou Liberation Sans.")


def escrever(draw, caixa, texto, tamanho, cor, *, negrito=False, entrelinha=10):
    """Quebra o texto por palavras e confere os limites reais dos glifos."""
    x, y, direita, inferior = caixa
    face = fonte(tamanho, negrito)

    def medir(linha):
        return draw.textbbox((0, 0), linha, font=face)

    linhas = []
    for paragrafo in texto.splitlines():
        linha = ""
        for palavra in paragrafo.split():
            candidata = f"{linha} {palavra}".strip()
            esquerda, _, fim, _ = medir(candidata)
            if linha and fim - esquerda > direita - x:
                linhas.append(linha)
                linha = palavra
            else:
                linha = candidata
        linhas.append(linha)

    metricas = [medir(linha) for linha in linhas]
    topo = min(limite[1] for limite in metricas)
    base = max(limite[3] for limite in metricas)
    passo = base - topo + entrelinha
    fim_y = y + passo * len(linhas) - entrelinha
    if fim_y > inferior or any(r - l > direita - x for l, _, r, _ in metricas):
        raise ValueError(f"Texto excede a caixa {caixa}: {texto!r}")

    for indice, (linha, limites) in enumerate(zip(linhas, metricas)):
        draw.text((x - limites[0], y - topo + indice * passo),
                  linha, font=face, fill=cor)
    return fim_y


def base_carrossel():
    imagem = Image.new("RGB", (1080, 1350), DARK)
    draw = ImageDraw.Draw(imagem)
    draw.rectangle((0, 0, 1079, 11), fill=RED)
    draw.rectangle((0, 0, 219, 11), fill=GOLD)
    draw.rounded_rectangle((76, 78, 628, 144), radius=14,
                           fill=PANEL, outline=BORDER, width=2)
    escrever(draw, (98, 100, 605, 128), SELO, 24, WHITE, negrito=True)
    return imagem, draw


def rodape_carrossel(draw, numero, *, capa=False):
    draw.line((76, 1205, 1004, 1205), fill=BORDER, width=2)
    escrever(draw, (76, 1246, 615, 1292), SOCIAL, 28, MUTED)
    if capa:
        escrever(draw, (762, 1246, 1004, 1292), "1/6  •  Arraste →",
                 28, GOLD, negrito=True)
    else:
        escrever(draw, (938, 1246, 1004, 1292), f"{numero}/6",
                 28, GOLD, negrito=True)


def capa():
    imagem, draw = base_carrossel()
    draw.rectangle((76, 241, 172, 248), fill=RED)
    escrever(draw, (76, 291, 1004, 586), "CHECKLIST DE\nSOBREVIVÊNCIA",
             96, WHITE, negrito=True, entrelinha=19)
    draw.rounded_rectangle((76, 604, 1004, 793), radius=24, fill=GOLD)
    escrever(draw, (111, 655, 970, 751), "ATÉ 28/02/2027", 91, INK, negrito=True)
    escrever(draw, (76, 894, 930, 1070),
             "6 passos práticos para não perder tempo até a prova",
             48, MUTED, entrelinha=16)
    rodape_carrossel(draw, 1, capa=True)
    return imagem


def slide_interno(slide):
    imagem, draw = base_carrossel()
    escrever(draw, (771, 206, 1004, 322), f"{slide.numero:02d}",
             147, GOLD, negrito=True)
    draw.line((76, 315, 745, 315), fill=BORDER, width=2)
    draw.rectangle((76, 312, 177, 319), fill=RED)
    escrever(draw, (76, 382, 1004, 594), slide.titulo,
             86, WHITE, negrito=True, entrelinha=18)
    draw.rounded_rectangle((76, 662, 1004, 1126), radius=26,
                           fill=PANEL, outline=BORDER, width=2)

    linhas_altura = 118 if len(slide.bullets) == 3 else 151
    topo = 735 if len(slide.bullets) == 3 else 781
    for indice, bullet in enumerate(slide.bullets):
        y = topo + indice * linhas_altura
        draw.ellipse((120, y + 11, 134, y + 25), fill=GOLD)
        escrever(draw, (163, y, 951, y + linhas_altura - 23), bullet,
                 38, WHITE)
        if indice < len(slide.bullets) - 1:
            draw.line((163, y + linhas_altura - 13, 951, y + linhas_altura - 13),
                      fill=BORDER, width=2)

    rodape_carrossel(draw, slide.numero)
    return imagem


def encerramento():
    imagem, draw = base_carrossel()
    escrever(draw, (76, 244, 1004, 359), "06  •  REVISÃO",
             88, WHITE, negrito=True)
    escrever(draw, (76, 379, 1004, 559), "24h / 7d / 30d\nATIVA",
             77, GOLD, negrito=True, entrelinha=18)
    draw.rounded_rectangle((76, 625, 1004, 971), radius=24, fill=GOLD)
    draw.rounded_rectangle((108, 662, 122, 934), radius=7, fill=RED)
    escrever(draw, (150, 684, 959, 741), "Acesse o link da bio/descrição:",
             35, INK, negrito=True)
    draw.line((150, 752, 958, 752), fill="#a65b04", width=2)
    escrever(draw, (150, 783, 959, 925), OFERTA, 47, INK, negrito=True)
    escrever(draw, (76, 1045, 996, 1130),
             "Salve este checklist para consultar toda semana", 35, WHITE)
    rodape_carrossel(draw, 6)
    return imagem


def pin():
    imagem = Image.new("RGB", (1000, 1500), PAPER)
    draw = ImageDraw.Draw(imagem)
    draw.rectangle((0, 0, 999, 413), fill=INK)
    draw.rectangle((0, 0, 999, 9), fill=RED)
    draw.rectangle((0, 0, 211, 9), fill=GOLD)
    escrever(draw, (62, 61, 938, 271), "TABELA DE REVISÃO\n24H / 7D / 30D",
             73, WHITE, negrito=True, entrelinha=17)
    escrever(draw, (65, 275, 925, 387),
             "Método prático para fixar matérias no CBM PE 2027 (Instituto AOCP)",
             35, MUTED)

    for indice, (periodo, fundo, cor, instrucao) in enumerate(REVISOES):
        y = 450 + indice * 245
        draw.rounded_rectangle((60, y, 940, y + 216), radius=22,
                               fill="#ffffff", outline="#ded8d0", width=2)
        draw.rounded_rectangle((86, y + 24, 309, y + 79), radius=11, fill=fundo)
        escrever(draw, (106, y + 38, 292, y + 74), periodo, 30, cor, negrito=True)
        escrever(draw, (88, y + 102, 904, y + 197), instrucao, 36, INK,
                 entrelinha=8)

    draw.rectangle((0, 1208, 999, 1499), fill=INK)
    draw.rectangle((0, 1208, 999, 1214), fill=GOLD)
    escrever(draw, (62, 1246, 938, 1287), "Link na bio/descrição:",
             32, GOLD, negrito=True)
    escrever(draw, (62, 1301, 938, 1398), OFERTA, 40, WHITE,
             negrito=True, entrelinha=9)
    escrever(draw, (62, 1420, 938, 1465), "•  Norteia Lab", 27, MUTED)
    return imagem


def main():
    CARROSSEL.mkdir(parents=True, exist_ok=True)
    capa().save(CARROSSEL / "slide_01_capa.png")
    for slide in SLIDES:
        slide_interno(slide).save(CARROSSEL / slide.arquivo)
    encerramento().save(CARROSSEL / "slide_06_cta.png")
    pin().save(READY / "pin_lote02_revisao_24h_7d_30d.png")


if __name__ == "__main__":
    main()
