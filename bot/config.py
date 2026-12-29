import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent.parent

@dataclass(frozen=True)

class Config:
    token: str
    ruta_respuesta: Path

def cargar_config():
    load_dotenv(BASE / ".env")
    token = os.getenv("DISCORD_TOKEN", "").strip()

    if not token:
        raise SystemExit("No hay token de discord")
    return Config(token = token,
                  ruta_respuesta = BASE / "responses" / "respuestas.json")