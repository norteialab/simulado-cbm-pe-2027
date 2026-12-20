#!/usr/bin/env python3
"""Agenda Shorts pela YouTube Data API v3 a partir de CSV ou JSON."""

from __future__ import annotations

import argparse
import csv
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SECRETS = ROOT / "automacoes/secrets"
CLIENT = SECRETS / "client_secret.json"
TOKEN = SECRETS / "youtube_token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
BRT = timezone(timedelta(hours=-3))
FIELDS = {"rede", "arquivo_midia", "data_brt", "hora_brt", "titulo", "link_utm"}


@dataclass(frozen=True)
class Publication:
    media: Path
    title: str
    description: str
    tags: list[str]
    link: str
    publish_at: datetime

    def body(self) -> dict:
        return {
            "snippet": {
                "title": self.title,
                "description": self.description,
                "tags": self.tags,
                "categoryId": "27",
                "defaultLanguage": "pt-BR",
            },
            "status": {"privacyStatus": "private", "publishAt": self.publish_at.isoformat()},
        }


def read_rows(path: Path, is_csv: bool) -> list:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if is_csv:
            reader = csv.DictReader(stream, strict=True)
            columns = reader.fieldnames or []
            if len(columns) != len(set(columns)) or not FIELDS.issubset(columns) or not (
                {"descricao", "legenda_copy"} & set(columns)
            ):
                raise ValueError("Cabeçalho CSV inválido. Informe os campos da agenda e descricao ou legenda_copy.")
            return list(reader)

        data = json.load(stream)
        if isinstance(data, dict):
            data = data.get("publicacoes", data.get("agenda"))
        if not isinstance(data, list):
            raise ValueError("Informe uma lista JSON ou um objeto com a lista publicacoes ou agenda.")
        return data


def field(row: dict, key: str) -> str:
    value = row.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} deve ser um texto não vazio.")
    return value.strip()


def publication(row: dict) -> Publication:
    media = ROOT / field(row, "arquivo_midia")
    if media.suffix.lower() != ".mp4" or not media.is_file() or not media.stat().st_size:
        raise ValueError(f"MP4 ausente ou inválido: {row['arquivo_midia']}")
    day = date.fromisoformat(field(row, "data_brt"))
    hour = time.fromisoformat(field(row, "hora_brt"))
    if hour.tzinfo is not None or hour.microsecond:
        raise ValueError("hora_brt deve usar HH:MM ou HH:MM:SS, sem fuso.")
    title = field(row, "titulo")
    link = field(row, "link_utm")
    url = urlsplit(link)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or any(char.isspace() for char in link)
        or parse_qs(url.query).get("utm_source") != ["youtube"]
    ):
        raise ValueError("link_utm deve ser uma URL com utm_source=youtube.")
    description = field(row, "descricao" if row.get("descricao") else "legenda_copy")
    if link not in description:
        description += f"\n\n{link}"
    tags = row.get("tags") or []
    if isinstance(tags, str):
        tags = [tag.strip() for tag in re.split(r"[,;|]", tags) if tag.strip()]
    if not isinstance(tags, list) or any(not isinstance(tag, str) or not tag.strip() for tag in tags):
        raise ValueError("tags deve ser uma lista de textos ou um texto separado por vírgulas.")
    tags = [tag.strip() for tag in tags]
    if len(title) > 100 or "\n" in title or "\r" in title or len(description.encode("utf-8")) > 5000:
        raise ValueError("Título ou descrição fora dos limites do YouTube.")
    if any(char in title + description for char in "<>"):
        raise ValueError("Título e descrição devem evitar os caracteres < e >.")
    if len(",".join(f'"{tag}"' if " " in tag else tag for tag in tags)) > 500:
        raise ValueError("Tags excedem o limite de 500 caracteres do YouTube.")
    return Publication(media, title, description, tags, link, datetime.combine(day, hour, BRT))


def load_schedule(path: Path, is_csv: bool) -> list[Publication]:
    schedule = []
    seen = set()
    for number, row in enumerate(read_rows(path, is_csv), 2 if is_csv else 1):
        try:
            if not isinstance(row, dict) or None in row or (is_csv and None in row.values()):
                raise ValueError("Registro com estrutura inválida.")
            if field(row, "rede").casefold() != "youtube":
                continue
            item = publication(row)
            key = (item.media.resolve(), item.publish_at)
            if key in seen:
                raise ValueError("Agendamento repetido para o mesmo MP4 e horário.")
            seen.add(key)
            schedule.append(item)
        except ValueError as error:
            raise ValueError(f"Registro {number}: {error}") from error
    if not schedule:
        raise ValueError("Nenhum agendamento para YouTube.")
    return schedule


def save_token(content: str) -> None:
    SECRETS.mkdir(mode=0o700, parents=True, exist_ok=True)
    # NamedTemporaryFile cria o arquivo com acesso restrito ao usuário.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=SECRETS, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(content)
            stream.close()
            temp.replace(TOKEN)
        finally:
            temp.unlink(missing_ok=True)


def upload(schedule: list[Publication]) -> None:
    try:
        from google.auth.exceptions import RefreshError
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError as error:
        raise ValueError(
            "Dependências ausentes. Execute:\n"
            "pip install --user google-api-python-client google-auth-oauthlib"
        ) from error

    if any(item.publish_at <= datetime.now(BRT) for item in schedule):
        raise ValueError("Todos os horários de upload devem estar no futuro.")
    credentials = Credentials.from_authorized_user_file(str(TOKEN), SCOPES) if TOKEN.is_file() else None
    if credentials and not credentials.valid and credentials.refresh_token:
        try:
            credentials.refresh(Request())
        except RefreshError:
            credentials = None
        else:
            save_token(credentials.to_json())
    if not credentials or not credentials.valid:
        if not CLIENT.is_file():
            raise ValueError("Salve o JSON OAuth do aplicativo para computador em automacoes/secrets/client_secret.json.")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
        credentials = flow.run_local_server(port=0, authorization_prompt_message="")
        save_token(credentials.to_json())

    with build("youtube", "v3", credentials=credentials, cache_discovery=False) as youtube:
        for item in schedule:
            if item.publish_at <= datetime.now(BRT):
                raise ValueError(f"O horário de {item.title} já passou. Confira os IDs concluídos antes de retomar.")
            media = MediaFileUpload(str(item.media), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
            request = youtube.videos().insert(part="snippet,status", body=item.body(), media_body=media)
            try:
                result = None
                while result is None:
                    progress, result = request.next_chunk(num_retries=3)
                    if progress:
                        print(f"{item.title} | {progress.progress():.0%}", flush=True)
            except HttpError as error:
                raise ValueError(
                    f"Upload interrompido em {item.title} (HTTP {error.resp.status}). "
                    "Confira os IDs concluídos e a fila no YouTube Studio antes de retomar."
                ) from error
            print(f"Agendado | {item.publish_at.isoformat()} | ID {result['id']} | {item.title}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--csv", type=Path)
    source.add_argument("--json", type=Path, help="Lista com os mesmos campos do CSV, ou objeto publicacoes/agenda.")
    parser.add_argument("--dry-run", action="store_true", help="Valida a agenda local sem autenticação.")
    args = parser.parse_args()
    try:
        schedule = load_schedule(args.csv or args.json, is_csv=args.csv is not None)
        for item in schedule:
            print(f"{item.publish_at.isoformat()} | {item.title} | {item.link}", flush=True)
        if not args.dry_run:
            upload(schedule)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Erro: {error}\n")


if __name__ == "__main__":
    main()
