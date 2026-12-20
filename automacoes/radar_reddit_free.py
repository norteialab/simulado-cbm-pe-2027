import argparse
import datetime
import json
import os
import urllib.request
import xml.etree.ElementTree as ET


SUBREDDITS = ("concursospublicos", "estudosBR", "Recife", "Pernambuco")
PRIORITARIOS = {"concursospublicos", "estudosBR"}
USER_AGENT = "NorteiaRadar/1.0 (+https://norteialab.github.io/simulado-cbm-pe-2027/)"
ATOM = {"atom": "http://www.w3.org/2005/Atom"}
BRT = datetime.timezone(datetime.timedelta(hours=-3))
JANELA = datetime.timedelta(days=7)
SAIDA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    "logs", "reddit_alvos_dia.json")
ENV = "/home/julia/.config/agy-telegram/.env"
CHAT_ID = 719887994
ACENTOS = str.maketrans("áàâãäéèêëíìîïóòôõöúùûüç", "aaaaaeeeeiiiiooooouuuuc")
TERMOS = set("concurso edital taf redacao revisao simulado aocp cbm bombeiro "
             "banca estudo questao prova cronograma".split())
VARIANTES = {"editais": "edital", "redacoes": "redacao", "revisoes": "revisao",
             "questoes": "questao"}


def termos_relevantes(texto):
    normalizado = texto.casefold().translate(ACENTOS)
    palavras = "".join(c if c.isalnum() else " " for c in normalizado).split()
    return {VARIANTES.get(palavra, palavra.removesuffix("s")) for palavra in palavras} & TERMOS


def texto_do_post(entrada):
    conteudo = entrada.find("atom:content", ATOM)
    if conteudo is None:
        return ""
    texto = conteudo.text or ""
    if conteudo.get("type") != "html":
        return texto
    # O Reddit marca o corpo do post com esta div no HTML do feed Atom.
    _, marcador, corpo = texto.partition('<div class="md">')
    if not marcador:
        return ""
    try:
        elemento = ET.fromstring("<div>" + corpo.split("</div>", 1)[0] + "</div>")
    except ET.ParseError:
        return ""
    return " ".join(elemento.itertext())


def ler_feed(subreddit):
    pedido = urllib.request.Request(
        f"https://www.reddit.com/r/{subreddit}/new/.rss",
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(pedido, timeout=15) as resposta:
        feed = ET.parse(resposta).getroot()
    if feed.tag != f"{{{ATOM['atom']}}}feed":
        raise ValueError("Feed Atom inválido.")
    return feed.findall("atom:entry", ATOM)


def selecionar(agora):
    total_lidos = feeds_lidos = 0
    candidatos = []
    for subreddit in SUBREDDITS:
        try:
            entradas = ler_feed(subreddit)
        except (OSError, ET.ParseError, ValueError) as erro:
            codigo = getattr(erro, "code", None)
            detalhe = f"HTTP {codigo}" if codigo else type(erro).__name__
            os.write(2, f"Falha ao ler r/{subreddit} ({detalhe}).\n".encode())
            continue
        feeds_lidos += 1
        total_lidos += len(entradas)
        for entrada in entradas:
            data = entrada.findtext("atom:published", "", ATOM).strip()
            if data.endswith("Z"):
                data = data[:-1] + "+00:00"
            try:
                publicado = datetime.datetime.fromisoformat(data)
            except ValueError:
                continue
            if publicado.tzinfo is None or not agora - JANELA <= publicado <= agora:
                continue
            titulo = " ".join(entrada.findtext("atom:title", "", ATOM).split())
            link_atom = entrada.find("atom:link", ATOM)
            link = link_atom.get("href", "").strip() if link_atom is not None else ""
            termos = termos_relevantes(titulo + " " + texto_do_post(entrada))
            if titulo and link and termos:
                publicado = publicado.astimezone(BRT)
                prioridade = (subreddit in PRIORITARIOS, publicado.date(), len(termos), publicado)
                candidatos.append((prioridade, {
                    "subreddit": subreddit,
                    "titulo": titulo,
                    "link": link,
                    "publicado_em": publicado.isoformat(timespec="seconds"),
                }))
    if not feeds_lidos:
        raise RuntimeError("Nenhum feed do Reddit pôde ser lido.")
    candidatos.sort(key=lambda candidato: candidato[0], reverse=True)
    return {
        "gerado_em": agora.isoformat(timespec="seconds"),
        "total_lidos": total_lidos,
        "alvos": [alvo for _, alvo in candidatos[:3]],
    }


def gravar(resultado):
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    temporario = f"{SAIDA}.{os.getpid()}.tmp"
    with open(temporario, "x", encoding="utf-8") as arquivo:
        try:
            arquivo.write(resultado + "\n")
            arquivo.flush()
            os.replace(temporario, SAIDA)
        finally:
            if os.path.exists(temporario):
                os.unlink(temporario)


def token_telegram():
    with open(ENV, encoding="utf-8") as arquivo:
        for linha in arquivo:
            chave, separador, valor = linha.strip().removeprefix("export ").partition("=")
            if separador and chave.strip() == "TELEGRAM_BOT_TOKEN":
                token = valor.split("#", 1)[0].strip().strip("'\"")
                numero, dois_pontos, segredo = token.partition(":")
                if numero.isascii() and numero.isdigit() and dois_pontos and segredo and all(
                    c.isascii() and (c.isalnum() or c in "_-") for c in segredo
                ):
                    return token
    raise RuntimeError("TELEGRAM_BOT_TOKEN ausente ou inválido.")


def notificar(alvos):
    token = token_telegram()
    linhas = ["Radar Reddit · posts recentes"]
    for alvo in alvos:
        linhas.append(f"\nr/{alvo['subreddit']} · {alvo['titulo'][:180]}\n{alvo['link']}")
    if not alvos:
        linhas.append("Nenhum post relevante nos últimos 7 dias.")
    corpo = json.dumps({"chat_id": CHAT_ID, "text": "\n".join(linhas)}).encode("utf-8")
    pedido = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=corpo,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            enviado = json.load(resposta).get("ok")
    except (OSError, ValueError):
        raise RuntimeError("Falha ao enviar resumo ao Telegram.") from None
    if enviado is not True:
        raise RuntimeError("Telegram recusou o resumo.")


def main():
    parser = argparse.ArgumentParser(description="Seleciona posts recentes dos feeds do Reddit.")
    parser.add_argument("--notify", action="store_true", help="Envia um resumo ao Telegram.")
    parser.add_argument("--dry-run", action="store_true", help="Imprime o JSON sem gravar ou enviar.")
    args = parser.parse_args()
    try:
        dados = selecionar(datetime.datetime.now(BRT))
        resultado = json.dumps(dados, ensure_ascii=False, indent=2)
        if args.dry_run:
            print(resultado)
            return 0
        gravar(resultado)
        if args.notify:
            notificar(dados["alvos"])
    except (OSError, RuntimeError) as erro:
        detalhe = str(erro) if isinstance(erro, RuntimeError) else type(erro).__name__
        os.write(2, f"Erro no radar: {detalhe}\n".encode())
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
