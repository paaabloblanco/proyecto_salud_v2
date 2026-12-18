"""Datos de prueba compartidos por varios archivos de tests.

Es un módulo normal (no conftest.py) porque se usa también fuera de los tests,
en constantes de módulo, donde las fixtures de pytest no se pueden usar.
"""

import json
from pathlib import Path


def sesion(tipo="pista", hora="19:00", duracion=90, intensidad="media", rpe=None) -> dict:
    """Datos de una sesión correcta. Cambia solo lo que el test necesite, por nombre:
    sesion(hora="10:00"), sesion(intensidad=None, rpe=8)...
    Pasar None equivale a no dar ese campo."""
    return {"tipo": tipo, "hora": hora, "duracion_min": duracion, "intensidad": intensidad, "rpe": rpe}


CARPETA_DATOS = Path(__file__).parent / "datos"


def dia_plan_ejemplo() -> dict:
    """Un día de plan escrito a mano (70 kg, carga media): 283 g hidratos, 127 g proteína, 51 g grasa.
    Devuelve un dict nuevo cada vez, así cada test puede cambiarlo sin afectar a los demás."""
    return json.loads((CARPETA_DATOS / "dia_plan_ejemplo.json").read_text(encoding="utf-8"))


def plan_ejemplo() -> dict:
    """Semana de 7 días iguales al día de ejemplo."""
    return {"dias": [dia_plan_ejemplo() for _ in range(7)]}


class ModeloFalso:
    """Devuelve las respuestas de la lista, una por llamada, y guarda los mensajes recibidos."""

    def __init__(self, *respuestas):
        self.respuestas = list(respuestas)
        self.mensajes = []
        self.esquemas = []

    def generar(self, instrucciones: str, mensaje: str, esquema: dict | None = None) -> str:
        self.mensajes.append(mensaje)
        self.esquemas.append(esquema)
        return self.respuestas.pop(0)
