"""Mensajes de error del formulario. Los datos se construyen con datos_semana, como en la ruta."""

import pytest
from pydantic import ValidationError

from app.formulario import datos_semana, mensajes_de_error
from app.modelos import Semana


def campos(peso_kg="70", **cambios) -> dict:
    datos = {"peso_kg": peso_kg}
    datos.update(cambios)
    return datos


def mensajes(formulario: dict) -> list[str]:
    datos, huecos = datos_semana(formulario)
    with pytest.raises(ValidationError) as info:
        Semana.model_validate(datos)
    return mensajes_de_error(info.value, huecos)


def test_datos_semana_salta_los_huecos_vacios():
    datos, huecos = datos_semana(campos(tipo_2_1="pista", hora_2_1="19:00"))
    assert len(datos["dias"][2]["sesiones"]) == 1
    assert huecos[2] == [1]
    assert huecos[0] == []


def test_peso_mal():
    assert mensajes(campos(peso_kg="10")) == ["El peso debe ser un número entre 30 y 200 kg."]


def test_peso_vacio():
    assert mensajes(campos(peso_kg="")) == ["El peso debe ser un número entre 30 y 200 kg."]


def test_falta_la_hora_nombra_dia_y_sesion():
    resultado = mensajes(campos(tipo_0_0="pista", duracion_0_0="90", intensidad_0_0="media"))
    assert resultado == ["Lunes, sesión 1: falta la hora o no es válida."]


def test_el_hueco_real_se_respeta():
    # Solo está relleno el 3.er hueco del viernes: el mensaje debe decir "sesión 3", no "sesión 1".
    resultado = mensajes(campos(tipo_4_2="gimnasio", hora_4_2="10:00", duracion_4_2="0", intensidad_4_2="suave"))
    assert resultado == ["Viernes, sesión 3: la duración debe ser un número entero de 1 a 360 minutos."]


def test_intensidad_y_rpe_a_la_vez():
    resultado = mensajes(campos(tipo_1_0="pista", hora_1_0="19:00", duracion_1_0="90",
                                intensidad_1_0="media", rpe_1_0="7"))
    assert resultado == ["Martes, sesión 1: Da la intensidad o el RPE, no los dos."]


def test_rpe_fuera_de_rango():
    resultado = mensajes(campos(tipo_1_0="pista", hora_1_0="19:00", duracion_1_0="90", rpe_1_0="11"))
    assert resultado == ["Martes, sesión 1: el RPE debe ser un número entero de 1 a 10."]


def test_solapes_nombra_el_dia():
    resultado = mensajes(campos(
        tipo_6_0="pista", hora_6_0="19:00", duracion_6_0="90", intensidad_6_0="media",
        tipo_6_1="gimnasio", hora_6_1="20:00", duracion_6_1="45", intensidad_6_1="suave",
    ))
    assert len(resultado) == 1
    assert resultado[0].startswith("Domingo: ")
    assert "se solapan" in resultado[0]


def test_varios_errores_salen_todos():
    resultado = mensajes(campos(peso_kg="", tipo_0_0="pista", duracion_0_0="90", intensidad_0_0="media"))
    assert len(resultado) == 2


def test_tipo_inventado():
    resultado = mensajes(campos(tipo_0_0="piscina", hora_0_0="19:00", duracion_0_0="90", intensidad_0_0="media"))
    assert resultado == ["Lunes, sesión 1: el tipo de sesión no es válido."]
