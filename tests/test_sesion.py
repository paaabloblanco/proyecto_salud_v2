import pytest
from pydantic import ValidationError
from app.modelos import Sesion, Intensidad, TipoSesion


def sesion_valida() -> dict:
    """Una sesión correcta. Cada test copia esto y cambia lo que quiere romper."""
    return {"tipo": "pista", "hora": "19:00", "duracion_min": 90, "intensidad": "media"}


def test_sesion_valida_se_crea():
    sesion = Sesion(**sesion_valida())
    assert sesion.tipo is TipoSesion.PISTA
    assert sesion.nivel() is Intensidad.MEDIA


def test_tipo_inventado_falla():
    datos = sesion_valida() | {"tipo": "piscina"}
    with pytest.raises(ValidationError):
        Sesion(**datos)


def test_sin_hora_falla():
    datos = sesion_valida()
    del datos["hora"]
    with pytest.raises(ValidationError):
        Sesion(**datos)


@pytest.mark.parametrize("duracion", [0, -30, 361, 5400])
def test_duracion_fuera_de_limites_falla(duracion):
    datos = sesion_valida() | {"duracion_min": duracion}
    with pytest.raises(ValidationError):
        Sesion(**datos)


@pytest.mark.parametrize("duracion", [1, 360])
def test_duracion_en_el_limite_pasa(duracion):
    datos = sesion_valida() | {"duracion_min": duracion}
    assert Sesion(**datos).duracion_min == duracion


def test_sin_intensidad_ni_rpe_falla():
    datos = sesion_valida()
    del datos["intensidad"]
    with pytest.raises(ValidationError):
        Sesion(**datos)


def test_intensidad_y_rpe_a_la_vez_falla():
    datos = sesion_valida() | {"rpe": 5}
    with pytest.raises(ValidationError):
        Sesion(**datos)


@pytest.mark.parametrize("rpe", [0, 11, -1])
def test_rpe_fuera_de_limites_falla(rpe):
    datos = sesion_valida()
    del datos["intensidad"]
    with pytest.raises(ValidationError):
        Sesion(**datos, rpe=rpe)


@pytest.mark.parametrize(
    "rpe, esperado",
    [
        (1, Intensidad.SUAVE),
        (3, Intensidad.SUAVE),    # frontera
        (4, Intensidad.MEDIA),    # frontera
        (6, Intensidad.MEDIA),    # frontera
        (7, Intensidad.FUERTE),   # frontera
        (10, Intensidad.FUERTE),
    ],
)
def test_rpe_se_convierte_en_nivel(rpe, esperado):
    datos = sesion_valida()
    del datos["intensidad"]
    sesion = Sesion(**datos, rpe=rpe)
    assert sesion.rpe == rpe              # el RPE original no se pierde
    assert sesion.nivel() is esperado
