"""Une las piezas del plan: calendario -> motor de reglas -> IA.

Las rutas web solo llaman a estas funciones, así el orden de los pasos está en un único
sitio y se puede probar sin navegador.
"""

from app.calendario import clasificar_semana
from app.ia import ModeloTexto, generar_plan
from app.modelos import Semana
from app.plan import PlanSemana
from app.reglas import REGLAS_POR_DIA, ObjetivoDiaGramos


def calcular_objetivos(semana: Semana) -> list[ObjetivoDiaGramos]:
    """Objetivo en gramos de cada día (0 = lunes). Lo calcula SIEMPRE el código, nunca la IA."""
    tipos = clasificar_semana(semana)
    return [REGLAS_POR_DIA[tipo].calcular_gramos(semana.peso_kg, tipo) for tipo in tipos]


def planificar(
    semana: Semana,
    rechazados: list[str],
    modelo: ModeloTexto | None = None,
) -> tuple[list[ObjetivoDiaGramos], PlanSemana]:
    """Objetivos + plan de la IA ya verificado contra ellos.

    Devuelve también los objetivos porque la página los enseña al lado del plan
    (con el motivo de cada día, que sale del motor de reglas). Lanza ErrorIA si
    la IA no consigue un plan válido.
    """
    objetivos = calcular_objetivos(semana)
    plan = generar_plan(semana, objetivos, rechazados, modelo)
    return objetivos, plan
