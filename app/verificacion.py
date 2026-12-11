"""Verificación de dominio: ¿cumple el plan los objetivos del motor de reglas?

Pydantic ya comprobó la forma del plan; aquí se comprueba lo nutricional.
Devuelve la lista de problemas en texto: vacía = cumple. Esos textos sirven para
pedir a la IA que ajuste el plan, así que nombran el día, el nutriente y el rango.
"""

import math

from app.plan import DiaPlan, PlanSemana
from app.reglas import ObjetivoDiaGramos, Rango

NOMBRES_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fuera_de_rango(valor: float, rango: Rango) -> bool:
    return valor < rango.minimo or valor > rango.maximo


# Redondeos para MOSTRAR cifras cerca de un límite sin cambiar la conclusión.
# round(x, 6) antes de floor/ceil: con decimales binarios, 1,6 × 75 puede dar
# 120,00000000000001, y ceil() lo convertiría en 121.
def hacia_abajo(x: float) -> int:
    return math.floor(round(x, 6))


def hacia_arriba(x: float) -> int:
    return math.ceil(round(x, 6))


def limites_mostrados(rango: Rango) -> tuple[int, int]:
    """Límites enteros redondeados HACIA DENTRO (114,4-154,7 -> 115-154): quien apunte a
    ellos cumple seguro. Si el rango es más estrecho que un entero, se dejan los de round()."""
    minimo, maximo = hacia_arriba(rango.minimo), hacia_abajo(rango.maximo)
    if minimo > maximo:
        return round(rango.minimo), round(rango.maximo)
    return minimo, maximo


def valor_mostrado(valor: float, rango: Rango) -> int:
    """Valor fuera del rango redondeado HACIA FUERA (19,6 con mínimo 20 -> 19), para que
    el texto nunca parezca estar dentro cuando no lo está ("20 %; debe estar entre 20 y 35")."""
    return hacia_abajo(valor) if valor < rango.minimo else hacia_arriba(valor)


def pista_ajuste(valor: float, rango: Rango, unidad: str) -> str:
    """Cuánto falta o sobra y a qué cifra apuntar, para que el reintento de la IA corrija
    con números concretos en vez de quedarse otra vez en el borde. Solo para valores fuera.
    La diferencia se redondea hacia arriba (mínimo 1): con 111,6 de 112 diría "faltan 0"."""
    if valor < rango.minimo:
        palabra, diferencia = "faltan", rango.minimo - valor
    else:
        palabra, diferencia = "sobran", valor - rango.maximo
    return f"{palabra} {max(1, math.ceil(diferencia))} {unidad}; apunta a unos {rango.centro():.0f} {unidad}"


def problemas_dia(dia: DiaPlan, objetivo: ObjetivoDiaGramos, nombre_dia: str) -> list[str]:
    totales = dia.totales()
    comprobaciones = [
        ("hidratos", totales.hidratos_g, objetivo.rango_hidratos_g, "g"),
        ("proteína", totales.proteina_g, objetivo.rango_proteina_g, "g"),
        ("grasa", totales.porcentaje_grasa(), objetivo.porcentaje_grasa, "% de la energía"),
    ]
    problemas = []
    for nutriente, valor, rango, unidad in comprobaciones:
        if fuera_de_rango(valor, rango):
            minimo, maximo = limites_mostrados(rango)
            problemas.append(
                f"El {nombre_dia}, {nutriente}: {valor_mostrado(valor, rango)} {unidad}; "
                f"debe estar entre {minimo} y {maximo} "
                f"({pista_ajuste(valor, rango, unidad)})."
            )
    return problemas


def problemas_plan(plan: PlanSemana, objetivos: list[ObjetivoDiaGramos]) -> list[str]:
    """Problemas de toda la semana. objetivos va en el mismo orden que plan.dias (0 = lunes)."""
    if len(objetivos) != len(plan.dias):
        raise ValueError("Hace falta un objetivo por cada día del plan")
    problemas = []
    for dia, objetivo, nombre in zip(plan.dias, objetivos, NOMBRES_DIAS):
        problemas.extend(problemas_dia(dia, objetivo, nombre))
    return problemas
