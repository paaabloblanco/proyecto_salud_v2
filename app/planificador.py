"""Une las piezas del plan: calendario -> motor de reglas -> horario -> catálogo -> verificación.

Las rutas web solo llaman a estas funciones, así el orden de los pasos está en un único
sitio y se puede probar sin navegador. Sin IA: los platos salen del catálogo y los macros
de la tabla CIQUAL (paso 4, decisiones.md 2026-12-17). La IA (app/ia.py) queda para cambiar
ingredientes (paso 5).
"""

from dataclasses import dataclass

from app.calendario import clasificar_semana
from app.catalogo import AlimentoCatalogo, Catalogo, cargar_catalogo
from app.horario import Horario, colocar_horas
from app.modelos import Semana
from app.montador import montar_semana
from app.plan import PlanSemana
from app.reglas import REGLAS_POR_DIA, ObjetivoDiaGramos
from app.verificacion import problemas_plan


class RechazoNoValido(ValueError):
    """Un alimento rechazado que no está en el catálogo: el navegador ha enviado algo raro."""


class PlanNoVerificado(RuntimeError):
    """Red de seguridad: el plan no cumple los objetivos. Si salta, hay un fallo en el código."""


@dataclass(frozen=True)
class ResultadoPlan:
    objetivos: list[ObjetivoDiaGramos]
    horarios: list[Horario]
    plan: PlanSemana
    alimentos: list[AlimentoCatalogo]    # los que aparecen en el plan, para marcar los que no gustan
    rechazados: list[AlimentoCatalogo]   # los que el jugador ha quitado


def calcular_objetivos(semana: Semana) -> list[ObjetivoDiaGramos]:
    """Objetivo en gramos de cada día (0 = lunes). Lo calcula SIEMPRE el código, nunca la IA."""
    tipos = clasificar_semana(semana)
    return [REGLAS_POR_DIA[tipo].calcular_gramos(semana.peso_kg, tipo) for tipo in tipos]


def comprobar_rechazados(ids: list[str], catalogo: Catalogo) -> list[AlimentoCatalogo]:
    """Los alimentos de esos ids. Lanza RechazoNoValido si alguno no existe: nunca se ignora
    en silencio (un id que no existe no quitaría nada y el jugador creería que sí)."""
    alimentos = [catalogo.alimento(i) for i in ids]
    if None in alimentos:
        raise RechazoNoValido("Uno de los alimentos quitados no existe en el catálogo.")
    return alimentos


def alimentos_del_plan(plan: PlanSemana, catalogo: Catalogo) -> list[AlimentoCatalogo]:
    """Alimentos distintos que salen en el plan, por orden alfabético."""
    por_nombre = catalogo.por_nombre()
    nombres = {a.nombre for dia in plan.dias for c in dia.comidas for a in c.alimentos}
    return sorted((por_nombre[n] for n in nombres), key=lambda a: a.nombre)


def planificar(semana: Semana, rechazados: list[str], catalogo: Catalogo | None = None) -> ResultadoPlan:
    """Plan de la semana sin los alimentos rechazados (ids), ya verificado.

    Lanza RechazoNoValido si un id no existe y DiaImposible (del montador) si algún día no
    se puede cumplir con los platos que quedan.
    """
    catalogo = catalogo or cargar_catalogo()
    quitados = comprobar_rechazados(rechazados, catalogo)
    objetivos = calcular_objetivos(semana)
    horarios = [colocar_horas(dia) for dia in semana.dias]
    plan = montar_semana(catalogo, objetivos, semana.peso_kg, rechazados, horarios)
    # montar_semana ya verifica cada día; se vuelve a comprobar la semana entera porque
    # nunca se muestra un plan que no cumple los objetivos (CLAUDE.md).
    if problemas_plan(plan, objetivos):
        raise PlanNoVerificado("El plan no cumple los objetivos.")
    return ResultadoPlan(objetivos, horarios, plan, alimentos_del_plan(plan, catalogo), quitados)
