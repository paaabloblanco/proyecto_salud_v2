"""Tests de app/planificador.py con un modelo FALSO: sin internet, sin clave y sin coste."""

import json

import pytest

from app.calendario import TipoDia
from app.ia import ErrorIA
from app.modelos import Dia, Semana, Sesion
from app.planificador import calcular_objetivos, planificar
from tests.ayudas import ModeloFalso, plan_ejemplo, sesion

SEMANA_MEDIA = Semana(dias=[Dia(sesiones=[Sesion(**sesion(hora="19:00"))]) for _ in range(7)], peso_kg=70)


def semana_con_partido_el_sabado() -> Semana:
    dias = [Dia(sesiones=[]) for _ in range(7)]
    dias[5] = Dia(sesiones=[Sesion(**sesion("partido", hora="18:00", intensidad="fuerte"))])
    return Semana(dias=dias, peso_kg=60)


# --- calcular_objetivos ---

def test_un_objetivo_por_dia_en_orden():
    objetivos = calcular_objetivos(semana_con_partido_el_sabado())
    assert [o.tipo_dia for o in objetivos] == [
        TipoDia.DESCANSO, TipoDia.DESCANSO, TipoDia.DESCANSO, TipoDia.DESCANSO,
        TipoDia.DIA_ANTES_PARTIDO, TipoDia.PARTIDO, TipoDia.DESCANSO,
    ]


def test_los_gramos_usan_el_peso():
    # Partido: 6-8 g/kg de hidratos; a 60 kg, 360-480 g.
    partido = calcular_objetivos(semana_con_partido_el_sabado())[5]
    assert partido.rango_hidratos_g.minimo == pytest.approx(360)
    assert partido.rango_hidratos_g.maximo == pytest.approx(480)


def test_cada_objetivo_lleva_el_motivo_del_motor_de_reglas():
    assert all(o.motivo for o in calcular_objetivos(SEMANA_MEDIA))


# --- planificar ---

def test_planificar_devuelve_objetivos_y_plan_verificado():
    modelo = ModeloFalso(json.dumps(plan_ejemplo()))
    objetivos, plan = planificar(SEMANA_MEDIA, [], modelo)
    assert len(objetivos) == 7 and len(plan.dias) == 7
    assert objetivos == calcular_objetivos(SEMANA_MEDIA)


def test_planificar_manda_a_la_ia_los_rechazados():
    modelo = ModeloFalso(json.dumps(plan_ejemplo()))
    planificar(SEMANA_MEDIA, ["brócoli"], modelo)
    assert "brócoli" in modelo.mensajes[0]


def test_planificar_no_atrapa_el_error_de_la_ia():
    """Si la IA no da un plan válido, el error llega a la ruta para que enseñe el mensaje."""
    modelo = ModeloFalso("no es json", "tampoco", "nada")
    with pytest.raises(ErrorIA):
        planificar(SEMANA_MEDIA, [], modelo)
