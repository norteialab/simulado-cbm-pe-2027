import argparse
import datetime
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET


FEEDS = (
    "https://news.google.com/rss/search?q=%22CBM+PE%22+AOCP+edital&hl=pt-BR&gl=BR&ceid=BR:pt-419",
    "https://news.google.com/rss/search?q=Bombeiros+Pernambuco+Instituto+AOCP+2026+OR+2027&hl=pt-BR&gl=BR&ceid=BR:pt-419",
)
STATE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "monitor_aocp_estado.json")
ENV = os.path.expanduser("~/.config/agy-telegram/.env")
CHAT_ID = 719887994
BRT = datetime.timezone(datetime.timedelta(hours=-3))
ACCENTS = str.maketrans("áàâãäéèêëíìîïóòôõöúùûüç", "aaaaaeeeeiiiiooooouuuuc")
RELEVANT = re.compile(
    r"\b(?:cbm\s*pe|bombeiros?|aocp|editais|edital|retificac(?:ao|oes)|"
    r"deferimentos?|loca(?:l|is) de provas?|gabaritos?)\b"
)


def timestamp():
    return datetime.datetime.now(BRT).isoformat(timespec="seconds")


def log(message):
    print(f"[{timestamp()}] {message}", flush=True)


def read_feeds():
    items = {}
    for index, url in enumerate(FEEDS, start=1):
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                root = ET.parse(response).getroot()
        except (OSError, ET.ParseError) as error:
            raise RuntimeError(f"Falha ao ler o feed RSS {index} ({type(error).__name__}).") from None
        channel = root.find("channel")
        if channel is None:
            raise RuntimeError(f"Feed RSS {index} sem canal válido.")
        for item in channel.findall("item"):
            title = " ".join(item.findtext("title", "").split())
            key = re.sub(r"[^a-z0-9]+", " ", title.casefold().translate(ACCENTS)).strip()
            if key:
                items.setdefault(key, (title, item.findtext("link", "").strip()))
    return items


def telegram_token():
    with open(ENV, encoding="utf-8") as env_file:
        for line in env_file:
            match = re.fullmatch(r"(?:export\s+)?TELEGRAM_BOT_TOKEN\s*=\s*"
                                 r"""(['"]?)([0-9]+:[A-Za-z0-9_-]+)\1(?:\s+#.*)?""",
                                 line.strip())
            if match:
                return match[2]
    raise RuntimeError("TELEGRAM_BOT_TOKEN ausente ou inválido.")


def send_alert(token, message):
    body = json.dumps({"chat_id": CHAT_ID, "text": message}).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            sent = json.load(response).get("ok")
    except (OSError, ValueError) as error:
        raise RuntimeError(f"Falha ao enviar alerta ao Telegram ({type(error).__name__}).") from None
    if sent is not True:
        raise RuntimeError("Telegram recusou o alerta.")


def save_state(state, mode):
    temporary = f"{STATE}.{os.getpid()}.tmp"
    with open(temporary, "x", encoding="utf-8") as output:
        try:
            os.fchmod(output.fileno(), mode & 0o777)
            json.dump(state, output, ensure_ascii=False, indent=2)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
            os.replace(temporary, STATE)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)


def check_feeds(state_file, items, dry_run):
    state = json.load(state_file)
    bootstrap = "rss_vistos" not in state
    seen = state.setdefault("rss_vistos", [])
    if not isinstance(seen, list) or not all(isinstance(key, str) for key in seen):
        raise RuntimeError("rss_vistos deve ser uma lista de títulos normalizados.")
    original_count = len(seen)
    seen_keys = set(seen)
    if bootstrap:
        seen.extend(items)
        log(f"Bootstrap{' simulado' if dry_run else ''}: {len(items)} títulos, sem alertas.")
    else:
        alerts = 0
        token = None
        try:
            for key, (title, link) in items.items():
                if key in seen_keys:
                    continue
                if RELEVANT.search(key):
                    message = f"Novo no RSS AOCP: {title[:300]}"
                    if link:
                        message += f"\n{link[:1000]}"
                    if dry_run:
                        log(message)
                    else:
                        if token is None:
                            token = telegram_token()
                        send_alert(token, message)
                    alerts += 1
                seen.append(key)
        except (OSError, RuntimeError):
            if not dry_run and len(seen) > original_count:
                save_state(state, os.fstat(state_file.fileno()).st_mode)
            raise
        log(f"{len(items)} títulos verificados, {alerts} alertas "
            f"{'simulados' if dry_run else 'enviados'}.")
    if not dry_run:
        state["verificado_em"] = timestamp()
        save_state(state, os.fstat(state_file.fileno()).st_mode)


def main():
    parser = argparse.ArgumentParser(description="Monitora notícias do edital por RSS.")
    parser.add_argument("--dry-run", action="store_true", help="Simula sem gravar estado ou enviar.")
    args = parser.parse_args()
    try:
        items = read_feeds()
        if args.dry_run:
            with open(STATE, encoding="utf-8") as state_file:
                check_feeds(state_file, items, dry_run=True)
        else:
            # Após uma substituição atômica, reabre o estado caso a trava seja do inode antigo.
            while True:
                with open(STATE, "r+", encoding="utf-8") as state_file:
                    os.lockf(state_file.fileno(), os.F_LOCK, 0)
                    if os.path.samestat(os.fstat(state_file.fileno()), os.stat(STATE)):
                        check_feeds(state_file, items, dry_run=False)
                        break
    except (OSError, ValueError, RuntimeError) as error:
        detail = str(error) if isinstance(error, RuntimeError) else type(error).__name__
        log(f"Erro: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
