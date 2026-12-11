"""Tests de POST /plan/comidas (paso 7). La IA se sustituye por una función falsa:
sin internet, sin clave y sin coste."""

import pytest
from fastapi.testclient import TestClient

from app import main
from app.ia import ErrorIA
from app.main import app
from app.plan import PlanSemana
from app.planificador import calcular_objetivos
from tests.ayudas import plan_ejemplo
from tests.test_rutas import formulario_semana

cliente = TestClient(app)


def semana_media() -> dict:
    """Formulario con una sesión media de 90 min cada día: el plan de ejemplo la cumple."""
    sesiones = {}
    for d in range(7):
        sesiones |= {f"tipo_{d}_0": "pista", f"hora_{d}_0": "19:00",
                     f"duracion_{d}_0": "90", f"intensidad_{d}_0": "media"}
    return formulario_semana(**sesiones)


@pytest.fixture
def ia_falsa(monkeypatch):
    """Sustituye planificar() en la ruta. Guarda las llamadas y devuelve el plan de ejemplo,
    o lanza el error que se le diga con ia_falsa.error = ErrorIA("...")."""

    class IAFalsa:
        def __init__(self):
            self.llamadas = []
            self.plan = plan_ejemplo()
            self.error = None

        def __call__(self, semana, rechazados):
            self.llamadas.append((semana, rechazados))
            if self.error:
                raise self.error
            return calcular_objetivos(semana), PlanSemana.model_validate(self.plan)

    falsa = IAFalsa()
    monkeypatch.setattr(main, "planificar", falsa)
    return falsa


# --- El botón en la página de objetivos ---

def test_resultados_tiene_el_boton_con_la_semana_en_campos_ocultos():
    respuesta = cliente.post("/plan", data=semana_media())
    assert 'action="/plan/comidas"' in respuesta.text
    assert '<input type="hidden" name="peso_kg" value="70">' in respuesta.text
    assert '<input type="hidden" name="filtro_alergias" value="no">' in respuesta.text
    assert '<input type="hidden" name="hora_0_0" value="19:00">' in respuesta.text


def test_un_campo_raro_se_escapa_en_los_campos_ocultos():
    """Un campo extra con comillas y HTML no puede romper el atributo value="..."."""
    respuesta = cliente.post("/plan", data=semana_media() | {"x": '"><script>alert(1)</script>'})
    assert "<script>alert(1)" not in respuesta.text
    assert "&#34;&gt;&lt;script&gt;" in respuesta.text


# --- Plan generado ---

def test_plan_muestra_las_comidas_y_los_totales(ia_falsa):
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert respuesta.status_code == 200
    comida = plan_ejemplo()["dias"][0]["comidas"][0]
    assert comida["nombre"] in respuesta.text
    assert comida["alimentos"][0]["nombre"] in respuesta.text
    # Totales del plan de ejemplo (283 g de hidratos) frente al objetivo (70 kg, media: 280-420)
    assert respuesta.text.count("hidratos 283 g") == 7
    assert "objetivo 280–420" in respuesta.text


def test_plan_muestra_el_motivo_del_motor_de_reglas_y_el_aviso(ia_falsa):
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert "Carga media (entreno medio de hasta 2 h)" in respuesta.text
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


def test_plan_llama_a_la_ia_una_vez_sin_rechazados(ia_falsa):
    cliente.post("/plan/comidas", data=semana_media())
    assert len(ia_falsa.llamadas) == 1
    semana, rechazados = ia_falsa.llamadas[0]
    assert semana.peso_kg == 70 and rechazados == []


def test_plan_permite_generar_otro_con_los_mismos_datos(ia_falsa):
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert "Generar otro plan" in respuesta.text
    assert '<input type="hidden" name="peso_kg" value="70">' in respuesta.text


def test_lo_que_devuelve_la_ia_se_escapa(ia_falsa):
    """La respuesta de la IA no es confiable: un nombre con HTML se muestra como texto."""
    ia_falsa.plan["dias"][0]["comidas"][0]["alimentos"][0]["nombre"] = "<script>alert(1)</script>"
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert "<script>alert(1)</script>" not in respuesta.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in respuesta.text


# --- Errores: la IA nunca se llama si algo no está bien ---

@pytest.mark.parametrize("campo", ["filtro_menor", "filtro_alergias", "filtro_medica", "filtro_tca"])
def test_campo_oculto_cambiado_a_si_no_genera_plan(ia_falsa, campo):
    """El filtro se vuelve a pasar en el servidor aunque la semana ya se validara antes."""
    respuesta = cliente.post("/plan/comidas", data=semana_media() | {campo: "si"})
    assert "acudir a un profesional" in respuesta.text
    assert ia_falsa.llamadas == []


def test_campo_del_filtro_borrado_no_genera_plan(ia_falsa):
    datos = semana_media()
    del datos["filtro_tca"]
    respuesta = cliente.post("/plan/comidas", data=datos)
    assert respuesta.status_code == 422
    assert ia_falsa.llamadas == []


def test_semana_manipulada_no_genera_plan(ia_falsa):
    respuesta = cliente.post("/plan/comidas", data=semana_media() | {"duracion_0_0": "-5"})
    assert respuesta.status_code == 422
    assert ia_falsa.llamadas == []


def test_error_de_la_ia_muestra_el_mensaje_y_permite_reintentar(ia_falsa):
    ia_falsa.error = ErrorIA("El servicio de IA no responde ahora mismo.")
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert respuesta.status_code == 503
    assert "El servicio de IA no responde ahora mismo." in respuesta.text
    assert "Volver a intentarlo" in respuesta.text
    assert '<input type="hidden" name="peso_kg" value="70">' in respuesta.text
