"""Tests de app/ia_sustitucion.py con un modelo FALSO: sin internet, sin clave y sin coste."""

import json

import pytest

from app.catalogo import Grupo, cargar_catalogo
from app.ia import ErrorIA
from app.ia_sustitucion import ESQUEMA, MAX_INTENTOS, elegir_sustituto, opciones, revisar_respuesta
from tests.ayudas import ModeloFalso

CATALOGO = cargar_catalogo()
PLATO = {p.id: p for p in CATALOGO.platos}
ARROZ_POLLO = PLATO["arroz_pollo"]


def respuesta(id_: str) -> str:
    return json.dumps({"sustituto": id_})


# --- Las opciones las decide el código ---

def test_opciones_del_mismo_grupo_sin_rechazados_ni_repetidos():
    ids = {a.id for a in opciones(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha", "pavo_lonchas"}, CATALOGO)}
    assert "ternera_picada" in ids and "merluza_cocinada" in ids
    assert "pollo_plancha" not in ids and "pavo_lonchas" not in ids
    assert all(CATALOGO.alimento(i).grupo is Grupo.PROTEINA for i in ids)


def test_sin_opciones_no_llama_a_la_ia():
    modelo = ModeloFalso()
    todas = {a.id for a in CATALOGO.alimentos if a.grupo is Grupo.GRASA}
    assert elegir_sustituto(ARROZ_POLLO, "aceite_oliva", todas, CATALOGO, modelo) == (None, None)
    assert modelo.mensajes == []


# --- Lo que devuelve la IA no es confiable ---

@pytest.mark.parametrize("texto, problema", [
    (None, "vacía"),
    ("", "vacía"),
    ("x" * 600, "demasiado larga"),
    ("no es json", "Formato"),
    ('{"sustituto": "ternera_picada", "motivo": "rica"}', "Formato"),   # campos de más
    ('{"sustituto": ""}', "Formato"),
    ('{"sustituto": "veneno"}', "no está en la lista"),
    ('{"sustituto": "pollo_plancha"}', "no está en la lista"),           # el propio rechazado
])
def test_respuestas_malas_se_rechazan(texto, problema):
    sustituto, problemas = revisar_respuesta(texto, {"ternera_picada", "merluza_cocinada"})
    assert sustituto is None and problema in problemas[0]


def test_respuesta_buena():
    assert revisar_respuesta(respuesta("ternera_picada"), {"ternera_picada"}) == ("ternera_picada", [])


# --- Flujo completo ---

def test_elige_el_sustituto_valido_y_lo_registra():
    modelo = ModeloFalso(respuesta("merluza_cocinada"))
    sustituto, llamada = elegir_sustituto(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha"}, CATALOGO, modelo)
    assert sustituto == "merluza_cocinada"
    assert llamada.valido and llamada.intentos == 1 and llamada.version_prompt
    assert modelo.esquemas == [ESQUEMA]


def test_reintenta_si_la_primera_respuesta_no_vale():
    modelo = ModeloFalso(respuesta("veneno"), respuesta("ternera_picada"))
    sustituto, llamada = elegir_sustituto(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha"}, CATALOGO, modelo)
    assert sustituto == "ternera_picada" and llamada.intentos == 2
    assert "no es válida" in modelo.mensajes[1]


def test_si_todas_fallan_devuelve_none_sin_lanzar():
    modelo = ModeloFalso(*[respuesta("veneno")] * MAX_INTENTOS)
    sustituto, llamada = elegir_sustituto(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha"}, CATALOGO, modelo)
    assert sustituto is None and not llamada.valido and llamada.problemas


def test_el_mensaje_solo_lleva_datos_del_catalogo():
    modelo = ModeloFalso(respuesta("ternera_picada"))
    elegir_sustituto(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha"}, CATALOGO, modelo)
    datos = json.loads(modelo.mensajes[0])
    assert set(datos) == {"plato", "momento", "ingredientes", "no_le_gusta", "opciones"}
    assert datos["no_le_gusta"] == "Pechuga de pollo a la plancha"
    assert all(set(o) == {"id", "nombre"} for o in datos["opciones"])


def test_el_error_del_proveedor_llega_a_quien_llama():
    class Caido:
        def generar(self, instrucciones, mensaje, esquema=None):
            raise ErrorIA("El servicio de IA no responde ahora mismo.")

    with pytest.raises(ErrorIA):
        elegir_sustituto(ARROZ_POLLO, "pollo_plancha", {"pollo_plancha"}, CATALOGO, Caido())
