"""Configuración leída del archivo .env (que NUNCA se sube a git).

Se lee al llamar a obtener_ajustes(), no al importar el módulo: así la web sin IA y
los tests funcionan aunque no exista .env.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ_PROYECTO = Path(__file__).parent.parent


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ_PROYECTO / ".env", env_file_encoding="utf-8", extra="ignore")

    # SecretStr: si se imprime el objeto sale "**********", así la clave no acaba en un log.
    gemini_api_key: SecretStr
    modelo_ia: str


@lru_cache
def obtener_ajustes() -> Ajustes:
    """Lee .env una sola vez (lru_cache guarda el resultado). Falla si faltan datos."""
    return Ajustes()
