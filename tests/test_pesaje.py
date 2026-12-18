"""Tests de app/pesaje.py: la calculadora de sudor perdido."""

import pytest
from pydantic import ValidationError

from app.pesaje import EntradaPesaje, calcular_pesaje, leer_pesaje


def pesaje(antes=70.0, despues=69.0, bebido=0.5, duracion=None):
    return calcular_pesaje(EntradaPesaje(peso_antes_kg=antes, peso_despues_kg=despues,
                                         bebido_l=bebido, duracion_min=duracion))


# --- Cálculo ---

def test_sudor_es_lo_perdido_mas_lo_bebido():
    r = pesaje(70, 69, 0.5)
    assert r.perdida_kg == pytest.approx(1)
    assert r.sudor_l == pytest.approx(1.5)
    assert r.porcentaje == pytest.approx(100 / 70)


def test_reponer_es_125_a_150_por_ciento_de_lo_perdido():
    r = pesaje(70, 68.6, 0)
    assert r.reponer_l.minimo == pytest.approx(1.4 * 1.25)
    assert r.reponer_l.maximo == pytest.approx(1.4 * 1.5)
    assert any("125–150 %" in c and "salado" in c for c in r.consejos)


def test_tasa_por_hora_solo_con_duracion():
    assert pesaje(duracion=None).tasa_l_h is None
    assert pesaje(70, 69, 0.5, duracion=90).tasa_l_h == pytest.approx(1.0)


# --- Valoración ---

def test_menos_del_2_por_ciento_esta_dentro_de_la_referencia():
    assert "dentro de la referencia" in pesaje(70, 69).valoracion


@pytest.mark.parametrize("antes, despues", [(70, 68.6), (70, 68.0), (55, 53.9), (80.5, 78.89)])
def test_2_por_ciento_o_mas_aconseja_beber_mas(antes, despues):
    """Justo el 2 % ya no es "menos del 2 %", aunque la resta salga 1,9999999 por los decimales."""
    assert "beber algo más" in pesaje(antes, despues).valoracion


def test_terminar_pesando_mas_avisa_y_no_manda_reponer():
    r = pesaje(70, 70.4, 1.5)
    assert r.perdida_kg < 0
    assert r.reponer_l is None
    assert "pesando más" in r.valoracion
    assert r.sudor_l == pytest.approx(1.1)


def test_mismo_peso_sin_beber_no_da_negativos():
    r = pesaje(70, 70, 0)
    assert r.sudor_l == 0 and r.reponer_l is None


@pytest.mark.parametrize("despues, bebido, duracion", [
    (68, 0.3, 60),     # 2,3 L en 1 h: más de 1,2 L/h
    (69.5, 0.2, 150),  # más de 2 h
])
def test_sudor_alto_o_sesion_larga_menciona_el_sodio(despues, bebido, duracion):
    assert any("sodio" in c for c in pesaje(70, despues, bebido, duracion).consejos)


def test_sesion_normal_no_menciona_el_sodio():
    assert not any("sodio" in c for c in pesaje(70, 69.5, 0.3, 60).consejos)


# --- Entradas raras ---

@pytest.mark.parametrize("campos", [
    {"peso_antes_kg": 20},              # fuera de 30-200
    {"peso_despues_kg": 250},
    {"bebido_l": -1},
    {"bebido_l": 11},
    {"duracion_min": 0},
    {"duracion_min": 1000},
    {"peso_antes_kg": 70, "peso_despues_kg": 7},     # errata: 7 en vez de 70
    {"peso_antes_kg": 70, "peso_despues_kg": 62},    # más del 10 %: no es creíble
    {"extra": 1},                                     # campos de más, rechazados
])
def test_entradas_imposibles_dan_error(campos):
    datos = {"peso_antes_kg": 70, "peso_despues_kg": 69, "bebido_l": 0.5} | campos
    with pytest.raises(ValidationError):
        EntradaPesaje(**datos)


def test_leer_pesaje_acepta_coma_decimal_y_vacios():
    datos = leer_pesaje({"peso_antes_kg": " 70,5 ", "peso_despues_kg": "69.8", "bebido_l": "0", "duracion_min": ""})
    assert datos == {"peso_antes_kg": "70.5", "peso_despues_kg": "69.8", "bebido_l": "0", "duracion_min": None}
    assert EntradaPesaje(**datos).peso_antes_kg == 70.5


def test_leer_pesaje_con_campos_que_faltan():
    assert leer_pesaje({}) == dict.fromkeys(["peso_antes_kg", "peso_despues_kg", "bebido_l", "duracion_min"])
