"""Tests de app/planificador.py: calendario -> reglas -> horario -> catálogo, sin IA."""

import pytest

from app import planificador
from app.calendario import TipoDia
from app.catalogo import cargar_catalogo
from app.modelos import Dia, Semana, Sesion
from app.montador import DiaImposible
from app.planificador import PlanNoVerificado, RechazoNoValido, calcular_objetivos, planificar
from app.verificacion import problemas_plan
from tests.ayudas import sesion

CATALOGO = cargar_catalogo()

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

def nombres_en_el_plan(plan) -> set[str]:
    return {a.nombre for d in plan.dias for c in d.comidas for a in c.alimentos}


def test_planificar_devuelve_un_plan_verificado_de_7_dias():
    r = planificar(SEMANA_MEDIA, [])
    assert len(r.plan.dias) == len(r.horarios) == len(r.objetivos) == 7
    assert r.objetivos == calcular_objetivos(SEMANA_MEDIA)
    assert problemas_plan(r.plan, r.objetivos) == []
    assert r.rechazados == []


def test_las_horas_salen_del_horario_de_cada_dia():
    r = planificar(semana_con_partido_el_sabado(), [])
    sabado = {c.hora for c in r.plan.dias[5].comidas}
    assert set(r.horarios[5].horas.values()) <= sabado
    assert any("antes del partido" in m for m in r.horarios[5].motivos)


def test_alimentos_del_plan_sin_repetir_y_en_orden():
    r = planificar(SEMANA_MEDIA, [])
    nombres = [a.nombre for a in r.alimentos]
    assert nombres == sorted(set(nombres))
    assert set(nombres) == nombres_en_el_plan(r.plan)


def test_los_rechazados_no_salen_en_el_plan():
    r = planificar(SEMANA_MEDIA, ["avena", "arroz_cocido"])
    assert {"Copos de avena", "Arroz blanco cocido"}.isdisjoint(nombres_en_el_plan(r.plan))
    assert [a.id for a in r.rechazados] == ["avena", "arroz_cocido"]


@pytest.mark.parametrize("raro", ["brocoli", "", "Arroz blanco cocido", "<script>"])
def test_un_rechazado_que_no_existe_da_error_y_no_se_ignora(raro):
    with pytest.raises(RechazoNoValido):
        planificar(SEMANA_MEDIA, ["avena", raro])


def test_si_no_quedan_platos_lanza_dia_imposible():
    with pytest.raises(DiaImposible):
        planificar(SEMANA_MEDIA, [a.id for a in CATALOGO.alimentos])


def test_red_de_seguridad_si_el_plan_no_cumple(monkeypatch):
    """Si un día el montador fallara, la semana se vuelve a comprobar y no sale."""
    monkeypatch.setattr(planificador, "problemas_plan", lambda plan, objetivos: ["no cumple"])
    with pytest.raises(PlanNoVerificado):
        planificar(SEMANA_MEDIA, [])


def test_semana_de_tres_sesiones_diarias_a_90_kg_tiene_plan():
    """Lo encontró /code-review: con pocos huecos para extras, los días pesados fallaban."""
    tres = Dia(sesiones=[Sesion(**sesion("pista", "09:00", 180, "fuerte")),
                         Sesion(**sesion("gimnasio", "15:00", 150, "fuerte")),
                         Sesion(**sesion("pista", "21:00", 150, "fuerte"))])
    r = planificar(Semana(dias=[tres] * 6 + [Dia()], peso_kg=90), [])
    assert problemas_plan(r.plan, r.objetivos) == []
