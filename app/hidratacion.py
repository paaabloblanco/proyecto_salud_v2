"""Orientación de hidratación por sesión y base diaria.

La calcula el código a partir del peso y de la hora de cada sesión; la IA no interviene.

Fuentes (detalle en docs/investigacion_nutricion.md y decisiones.md, 2026-12-04):
  - Antes: 5-7 mL/kg entre 4 y 2 h antes de empezar. UEFA 2021 (Collins et al., BJSM 55:416).
  - Durante: beber según la sed; perder menos del 2 % del peso como referencia.
    En futsal, los cambios ilimitados permiten beber a menudo (García-Jiménez et al. 2015).
  - Después: reponer con agua y una comida con algo salado (sin cifra de sodio: ninguna guía la fija).
  - Base diaria: EFSA 2010, 2,0 L (mujeres) y 2,5 L (hombres) de agua total, contando la de los alimentos.
PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA (dossier, sección 10 y V19).
"""

from datetime import time

from pydantic import BaseModel

from app.modelos import Dia, Sesion, TipoSesion, minuto_del_dia
from app.reglas import Rango

ML_POR_KG_ANTES = Rango(minimo=5, maximo=7)
HORAS_ANTES_DESDE = 4
HORAS_ANTES_HASTA = 2
PORCENTAJE_PERDIDA_MAXIMA = 2

BASE_DIARIA = "Unos 2–2,5 L de agua total al día, contando la de los alimentos."

MINUTOS_POR_DIA = 24 * 60


class HidratacionSesion(BaseModel):
    antes_ml: Rango
    antes_desde: time
    antes_hasta: time
    # True si la franja "antes" cae en el día anterior (sesión de madrugada).
    antes_dia_anterior: bool
    durante: str
    despues: str


def restar_horas(hora: time, horas: int) -> tuple[time, bool]:
    """Resta horas a una hora del día. Devuelve la nueva hora y si cae en el día anterior.

    Se trabaja en minutos y se usa % para dar la vuelta a medianoche: 01:00 - 4 h -> 21:00 (día anterior).
    """
    minutos = minuto_del_dia(hora) - horas * 60
    dia_anterior = minutos < 0
    minutos = int(minutos % MINUTOS_POR_DIA)
    return time(minutos // 60, minutos % 60), dia_anterior


def texto_durante(sesion: Sesion, peso_kg: float) -> str:
    perdida_max_kg = peso_kg * PORCENTAJE_PERDIDA_MAXIMA / 100
    if sesion.tipo is TipoSesion.GIMNASIO:
        momento = "en los descansos entre ejercicios"
    else:
        momento = "en cada cambio y en las pausas"
    return (
        f"Bebe según la sed {momento}. Como referencia, intenta no perder más de "
        f"{perdida_max_kg:.1f} kg ({PORCENTAJE_PERDIDA_MAXIMA} % de tu peso) en la sesión."
    )


TEXTO_DESPUES = "Repón con agua y una comida que lleve algo salado."


def hidratacion_sesion(sesion: Sesion, peso_kg: float) -> HidratacionSesion:
    """Orientación de antes, durante y después para una sesión."""
    desde, desde_dia_anterior = restar_horas(sesion.hora, HORAS_ANTES_DESDE)
    hasta, _ = restar_horas(sesion.hora, HORAS_ANTES_HASTA)
    return HidratacionSesion(
        antes_ml=Rango(
            minimo=ML_POR_KG_ANTES.minimo * peso_kg,
            maximo=ML_POR_KG_ANTES.maximo * peso_kg,
        ),
        antes_desde=desde,
        antes_hasta=hasta,
        antes_dia_anterior=desde_dia_anterior,
        durante=texto_durante(sesion, peso_kg),
        despues=TEXTO_DESPUES,
    )


def hidratacion_dia(dia: Dia, peso_kg: float) -> list[HidratacionSesion]:
    """Una orientación por sesión, en el mismo orden que dia.sesiones. Día sin sesiones -> []."""
    return [hidratacion_sesion(sesion, peso_kg) for sesion in dia.sesiones]
