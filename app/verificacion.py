"""Verificación de dominio: ¿cumple el plan los objetivos del motor de reglas?

Pydantic ya comprobó la forma del plan; aquí se comprueba lo nutricional.
Devuelve la lista de problemas en texto: vacía = cumple. Esos textos sirven para
pedir a la IA que ajuste el plan, así que nombran el día, el nutriente y el rango.
"""

from app.plan import DiaPlan, PlanSemana
from app.reglas import ObjetivoDiaGramos, Rango

NOMBRES_DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fuera_de_rango(valor: float, rango: Rango) -> bool:
    return valor < rango.minimo or valor > rango.maximo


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
            problemas.append(
                f"El {nombre_dia}, {nutriente}: {valor:.0f} {unidad}; "
                f"debe estar entre {rango.minimo:.0f} y {rango.maximo:.0f}."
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
