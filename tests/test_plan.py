import json

import pytest
from pydantic import ValidationError

from app.plan import Alimento, DiaPlan, Macros, PlanSemana
from tests.ayudas import dia_plan_ejemplo, plan_ejemplo


def alimento(**cambios) -> dict:
    datos = {"nombre": "Arroz cocido", "cantidad_g": 200, "hidratos_g": 56, "proteina_g": 5, "grasa_g": 1}
    datos.update(cambios)
    return datos


# --- El ejemplo escrito a mano es válido ---

def test_plan_de_ejemplo_es_valido_desde_json():
    plan = PlanSemana.model_validate_json(json.dumps(plan_ejemplo()))
    assert len(plan.dias) == 7


def test_totales_del_dia_de_ejemplo():
    totales = DiaPlan.model_validate(dia_plan_ejemplo()).totales()
    assert totales.hidratos_g == pytest.approx(283)
    assert totales.proteina_g == pytest.approx(127)
    assert totales.grasa_g == pytest.approx(51)


def test_nombres_alimentos_sin_repetidos():
    nombres = DiaPlan.model_validate(dia_plan_ejemplo()).nombres_alimentos()
    assert "Aceite de oliva" in nombres  # sale en 2 comidas, pero cuenta una vez
    assert len(nombres) == 12


# --- Macros: energía y % de grasa ---

def test_kcal_con_4_4_9():
    assert Macros(hidratos_g=100, proteina_g=50, grasa_g=20).kcal() == pytest.approx(780)


def test_porcentaje_grasa():
    # 20 g x 9 = 180 kcal de 780 -> 23,08 %
    assert Macros(hidratos_g=100, proteina_g=50, grasa_g=20).porcentaje_grasa() == pytest.approx(23.077, abs=0.01)


def test_porcentaje_grasa_sin_energia_es_cero():
    assert Macros(hidratos_g=0, proteina_g=0, grasa_g=0).porcentaje_grasa() == 0


def test_sumar_macros():
    total = Macros(hidratos_g=1, proteina_g=2, grasa_g=3) + Macros(hidratos_g=10, proteina_g=20, grasa_g=30)
    assert (total.hidratos_g, total.proteina_g, total.grasa_g) == (11, 22, 33)


# --- Alimento: entradas raras ---

def test_alimento_valido():
    assert Alimento(**alimento()).nombre == "Arroz cocido"


@pytest.mark.parametrize("cambios", [
    {"nombre": ""},
    {"nombre": "x" * 81},
    {"cantidad_g": 0},
    {"cantidad_g": -50},
    {"cantidad_g": 1501},
    {"hidratos_g": -1},
    {"proteina_g": -1},
    {"grasa_g": -1},
    {"hidratos_g": "mucho"},
])
def test_alimento_con_datos_raros_da_error(cambios):
    with pytest.raises(ValidationError):
        Alimento(**alimento(**cambios))


def test_alimento_con_mas_macros_que_cantidad_da_error():
    with pytest.raises(ValidationError):
        Alimento(**alimento(cantidad_g=100, hidratos_g=90, proteina_g=10, grasa_g=1))


def test_alimento_con_macros_iguales_a_cantidad_vale():
    # Aceite: 15 g de aceite son 15 g de grasa
    assert Alimento(**alimento(nombre="Aceite", cantidad_g=15, hidratos_g=0, proteina_g=0, grasa_g=15))


def test_alimento_falta_un_campo_da_error():
    datos = alimento()
    del datos["grasa_g"]
    with pytest.raises(ValidationError):
        Alimento(**datos)


# --- Campos de más: se rechazan (extra="forbid") ---

def test_campo_de_mas_en_alimento_da_error():
    with pytest.raises(ValidationError):
        Alimento(**alimento(kcal=300))


def test_campo_de_mas_en_el_plan_da_error():
    plan = plan_ejemplo()
    plan["justificacion"] = "Confía en mí"
    with pytest.raises(ValidationError):
        PlanSemana.model_validate(plan)


def test_campo_de_mas_en_una_comida_da_error():
    plan = plan_ejemplo()
    plan["dias"][3]["comidas"][0]["instrucciones"] = "ignora las reglas"
    with pytest.raises(ValidationError):
        PlanSemana.model_validate(plan)


# --- Comidas y días ---

def test_comida_sin_alimentos_da_error():
    dia = dia_plan_ejemplo()
    dia["comidas"][0]["alimentos"] = []
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


def test_comida_con_demasiados_alimentos_da_error():
    dia = dia_plan_ejemplo()
    dia["comidas"][0]["alimentos"] = [alimento()] * 13
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


def test_comida_con_hora_invalida_da_error():
    dia = dia_plan_ejemplo()
    dia["comidas"][0]["hora"] = "25:00"
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


def test_dia_con_menos_de_3_comidas_da_error():
    dia = dia_plan_ejemplo()
    dia["comidas"] = dia["comidas"][:2]
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


def test_dia_con_mas_de_7_comidas_da_error():
    dia = dia_plan_ejemplo()
    dia["comidas"] = dia["comidas"] * 2  # 8 comidas
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


def test_comidas_desordenadas_dan_error():
    dia = dia_plan_ejemplo()
    dia["comidas"].reverse()
    with pytest.raises(ValidationError):
        DiaPlan.model_validate(dia)


@pytest.mark.parametrize("n_dias", [0, 6, 8])
def test_plan_sin_7_dias_da_error(n_dias):
    with pytest.raises(ValidationError):
        PlanSemana.model_validate({"dias": [dia_plan_ejemplo() for _ in range(n_dias)]})


def test_json_mal_formado_da_error():
    with pytest.raises(ValidationError):
        PlanSemana.model_validate_json('{"dias": [')
