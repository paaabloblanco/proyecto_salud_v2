"""Tests de POST /plan/comidas (paso 4): el plan sale del catálogo, sin IA ni internet."""

from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app import main
from app.main import app
from app.planificador import planificar
from tests.test_rutas import formulario_semana

cliente = TestClient(app)


def semana_media() -> dict:
    """Formulario con una sesión media de 90 min cada día."""
    sesiones = {}
    for d in range(7):
        sesiones |= {f"tipo_{d}_0": "pista", f"hora_{d}_0": "19:00",
                     f"duracion_{d}_0": "90", f"intensidad_{d}_0": "media"}
    return formulario_semana(**sesiones)


def pedir_plan(datos: dict, *rechazados: str):
    """POST /plan/comidas con el campo rechazado repetido (uno por alimento). Un dict no puede
    repetir claves, así que el formulario se codifica a mano, como lo haría el navegador."""
    pares = list(datos.items()) + [("rechazado", i) for i in rechazados]
    return cliente.post("/plan/comidas", content=urlencode(pares),
                        headers={"Content-Type": "application/x-www-form-urlencoded"})


@pytest.fixture
def espia(monkeypatch):
    """Cuenta las llamadas a planificar() sin cambiar lo que hace."""
    llamadas = []

    def planificar_espiado(semana, rechazados):
        llamadas.append((semana, rechazados))
        return planificar(semana, rechazados)

    monkeypatch.setattr(main, "planificar", planificar_espiado)
    return llamadas


# --- El botón en la página de objetivos ---

def test_resultados_tiene_el_boton_con_la_semana_en_campos_ocultos():
    respuesta = cliente.post("/plan", data=semana_media())
    assert 'action="/plan/comidas"' in respuesta.text
    assert '<input type="hidden" name="peso_kg" value="70">' in respuesta.text
    assert '<input type="hidden" name="filtro_alergias" value="no">' in respuesta.text
    assert '<input type="hidden" name="hora_0_0" value="19:00">' in respuesta.text


def test_un_campo_desconocido_no_se_reenvia():
    """Lista cerrada de campos ocultos: lo que no se conoce no viaja con el plan."""
    respuesta = cliente.post("/plan", data=semana_media() | {"x": '"><script>alert(1)</script>'})
    assert 'name="x"' not in respuesta.text
    assert "alert(1)" not in respuesta.text


def test_un_campo_conocido_con_comillas_se_escapa():
    respuesta = cliente.post("/plan/comidas", data=semana_media() | {"hora_0_1": '"><b>x</b>'})
    assert "<b>x</b>" not in respuesta.text


# --- Plan generado ---

def test_plan_muestra_comidas_cantidades_y_totales(espia):
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert respuesta.status_code == 200
    assert len(espia) == 1 and espia[0][1] == []
    assert respuesta.text.count("Total del día: hidratos") == 7
    assert "objetivo 280–420" in respuesta.text           # 70 kg, carga media: 4-6 g/kg
    assert "peso cocinado" in respuesta.text
    assert "CIQUAL" in respuesta.text


def test_plan_muestra_el_motivo_del_motor_de_reglas_y_el_aviso():
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert "Carga media (entreno medio de hasta 2 h)" in respuesta.text
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


def test_plan_muestra_los_motivos_del_horario():
    datos = formulario_semana(tipo_5_0="partido", hora_5_0="18:00", duracion_5_0="90", intensidad_5_0="fuerte")
    respuesta = cliente.post("/plan/comidas", data=datos)
    assert respuesta.status_code == 200
    assert "antes del partido de las 18:00" in respuesta.text


def test_plan_ofrece_casillas_para_quitar_alimentos():
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert '<input type="checkbox" name="rechazado" value="' in respuesta.text
    assert "Generar otro plan" in respuesta.text
    assert '<input type="hidden" name="peso_kg" value="70">' in respuesta.text


def test_los_rechazados_no_salen_y_se_pueden_recuperar(espia):
    respuesta = pedir_plan(semana_media(), "arroz_cocido", "avena")
    assert respuesta.status_code == 200
    assert espia[0][1] == ["arroz_cocido", "avena"]
    assert "Arroz blanco cocido (" not in respuesta.text        # no está en ninguna comida
    assert 'value="arroz_cocido" checked>' in respuesta.text    # marcado: se puede desmarcar


def test_rechazado_repetido_cuenta_una_vez(espia):
    pedir_plan(semana_media(), "avena", "avena")
    assert espia[0][1] == ["avena"]


def test_rechazado_inventado_no_genera_plan():
    respuesta = pedir_plan(semana_media(), "avena", "veneno")
    assert respuesta.status_code == 422
    assert "no existe en el catálogo" in respuesta.text
    assert "Total del día" not in respuesta.text
    assert "Volver a intentarlo" in respuesta.text
    assert "veneno" not in respuesta.text


def test_si_no_quedan_platos_lo_explica_y_deja_recuperar_alimentos():
    from app.catalogo import cargar_catalogo
    todos = [a.id for a in cargar_catalogo().alimentos]
    respuesta = pedir_plan(semana_media(), *todos)
    assert respuesta.status_code == 422
    assert "Prueba a recuperar alguno" in respuesta.text
    assert 'value="avena" checked>' in respuesta.text
    assert "Total del día" not in respuesta.text


# --- Errores: nunca se monta un plan si algo no está bien ---

@pytest.mark.parametrize("campo", ["filtro_menor", "filtro_alergias", "filtro_medica", "filtro_tca"])
def test_campo_oculto_cambiado_a_si_no_genera_plan(espia, campo):
    """El filtro se vuelve a pasar en el servidor aunque la semana ya se validara antes."""
    respuesta = cliente.post("/plan/comidas", data=semana_media() | {campo: "si"})
    assert "acudir a un profesional" in respuesta.text
    assert espia == []


def test_campo_del_filtro_borrado_no_genera_plan(espia):
    datos = semana_media()
    del datos["filtro_tca"]
    respuesta = cliente.post("/plan/comidas", data=datos)
    assert respuesta.status_code == 422
    assert espia == []


def test_semana_manipulada_no_genera_plan(espia):
    respuesta = cliente.post("/plan/comidas", data=semana_media() | {"duracion_0_0": "-5"})
    assert respuesta.status_code == 422
    assert espia == []


def test_dia_imposible_sin_rechazados_no_ofrece_reintentar(monkeypatch):
    """Lo encontró /code-review: sin nada quitado, reintentar da lo mismo."""
    from app.montador import DiaImposible

    def falla(semana, rechazados):
        raise DiaImposible("El lunes no se llega al objetivo con los platos disponibles.")

    monkeypatch.setattr(main, "planificar", falla)
    respuesta = cliente.post("/plan/comidas", data=semana_media())
    assert respuesta.status_code == 422
    assert "Prueba a cambiar la semana" in respuesta.text
    assert "recuperar" not in respuesta.text
    assert "Volver a intentarlo" not in respuesta.text
    assert "Cambiar la semana" in respuesta.text


@pytest.mark.parametrize("ruta", ["/plan", "/plan/comidas"])
def test_filtro_repetido_con_si_y_no_no_genera_plan(espia, ruta):
    """Lo encontró /code-review: get() solo leía el último valor y el "sí" se perdía."""
    pares = [(k, v) for k, v in semana_media().items() if k != "filtro_alergias"]
    pares += [("filtro_alergias", "si"), ("filtro_alergias", "no")]
    respuesta = cliente.post(ruta, content=urlencode(pares),
                             headers={"Content-Type": "application/x-www-form-urlencoded"})
    assert "acudir a un profesional" in respuesta.text
    assert espia == []
