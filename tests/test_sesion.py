import pytest
from pydantic import ValidationError
from app.modelos import Sesion, Intensidad, TipoSesion
from tests.ayudas import sesion


def test_sesion_correcta_se_crea():
    creada = Sesion(**sesion())
    assert creada.tipo is TipoSesion.PISTA
    assert creada.nivel() is Intensidad.MEDIA


def test_tipo_inventado_falla():
    with pytest.raises(ValidationError):
        Sesion(**sesion(tipo="piscina"))


def test_sin_hora_falla():
    with pytest.raises(ValidationError):
        Sesion(**sesion(hora=None))


@pytest.mark.parametrize("duracion", [0, -30, 361, 5400])
def test_duracion_fuera_de_limites_falla(duracion):
    with pytest.raises(ValidationError):
        Sesion(**sesion(duracion=duracion))


@pytest.mark.parametrize("duracion", [1, 360])
def test_duracion_en_el_limite_pasa(duracion):
    assert Sesion(**sesion(duracion=duracion)).duracion_min == duracion


def test_sin_intensidad_ni_rpe_falla():
    with pytest.raises(ValidationError, match="intensidad o RPE"):
        Sesion(**sesion(intensidad=None))


def test_intensidad_y_rpe_a_la_vez_falla():
    with pytest.raises(ValidationError, match="no los dos"):
        Sesion(**sesion(rpe=5))


@pytest.mark.parametrize("rpe", [0, 11, -1])
def test_rpe_fuera_de_limites_falla(rpe):
    with pytest.raises(ValidationError):
        Sesion(**sesion(intensidad=None, rpe=rpe))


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
    creada = Sesion(**sesion(intensidad=None, rpe=rpe))
    assert creada.rpe == rpe              # el RPE original no se pierde
    assert creada.nivel() is esperado
