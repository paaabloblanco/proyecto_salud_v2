"""Tests de GET y POST /pesaje: la página de la calculadora de pesaje."""

import pytest
from fastapi.testclient import TestClient

from app.filtro import PREGUNTAS
from app.main import app

cliente = TestClient(app)
FILTRO_NO = {campo: "no" for campo in PREGUNTAS}


def test_la_pagina_de_inicio_enlaza_la_calculadora():
    assert 'href="/pesaje"' in cliente.get("/").text


def test_formulario_vacio():
    respuesta = cliente.get("/pesaje")
    assert respuesta.status_code == 200
    assert 'name="peso_antes_kg"' in respuesta.text
    assert "Resultado" not in respuesta.text


def test_calcula_y_muestra_el_resultado():
    datos = FILTRO_NO | {"peso_antes_kg": "70", "peso_despues_kg": "69", "bebido_l": "0,5", "duracion_min": "90"}
    respuesta = cliente.post("/pesaje", data=datos)
    assert respuesta.status_code == 200
    assert "1.0 kg (1.4 % de tu peso)" in respuesta.text
    assert "1.5 L (1.0 L por hora)" in respuesta.text
    assert "1.2–1.5 L" in respuesta.text
    assert "dentro de la referencia" in respuesta.text
    assert 'value="70"' in respuesta.text          # lo escrito se mantiene
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


@pytest.mark.parametrize("cambio, mensaje", [
    ({"peso_antes_kg": ""}, "El peso de antes debe ser"),
    ({"peso_despues_kg": "abc"}, "El peso de después debe ser"),
    ({"bebido_l": "-1"}, "Lo bebido debe ser"),
    ({"duracion_min": "1,5"}, "La duración debe ser"),
    ({"peso_despues_kg": "7"}, "El peso de después debe ser"),
    ({"peso_despues_kg": "60"}, "revisa los datos"),
])
def test_datos_malos_vuelven_al_formulario_con_un_mensaje_claro(cambio, mensaje):
    datos = FILTRO_NO | {"peso_antes_kg": "70", "peso_despues_kg": "69", "bebido_l": "0.5"} | cambio
    respuesta = cliente.post("/pesaje", data=datos)
    assert respuesta.status_code == 422
    assert mensaje in respuesta.text
    assert "Resultado" not in respuesta.text


def test_lo_escrito_se_escapa():
    respuesta = cliente.post("/pesaje", data=FILTRO_NO | {"peso_antes_kg": '"><script>x</script>',
                                                          "peso_despues_kg": "69", "bebido_l": "0"})
    assert "<script>x</script>" not in respuesta.text


# --- Filtro de seguridad (lo pidió /code-review) ---

DATOS_BUENOS = {"peso_antes_kg": "70", "peso_despues_kg": "68", "bebido_l": "0.5"}


def test_el_formulario_tiene_las_preguntas_del_filtro():
    texto = cliente.get("/pesaje").text
    assert all(f'name="{campo}"' in texto for campo in PREGUNTAS)


@pytest.mark.parametrize("campo", list(PREGUNTAS))
def test_un_si_en_el_filtro_no_calcula_nada(campo):
    respuesta = cliente.post("/pesaje", data=FILTRO_NO | DATOS_BUENOS | {campo: "si"})
    assert "acudir a un profesional" in respuesta.text
    assert "Resultado" not in respuesta.text and "bebe unos" not in respuesta.text


def test_sin_responder_el_filtro_no_calcula_nada():
    respuesta = cliente.post("/pesaje", data=DATOS_BUENOS)
    assert respuesta.status_code == 422
    assert "Responde las 4 preguntas" in respuesta.text
    assert "Resultado" not in respuesta.text
    assert 'value="70"' in respuesta.text      # no se pierde lo escrito


def test_filtro_repetido_con_si_y_no_no_calcula_nada():
    from urllib.parse import urlencode
    pares = list((FILTRO_NO | DATOS_BUENOS).items()) + [("filtro_menor", "si")]
    respuesta = cliente.post("/pesaje", content=urlencode(pares),
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert "acudir a un profesional" in respuesta.text
