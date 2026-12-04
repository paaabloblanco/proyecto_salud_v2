import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app, leer_semana

cliente = TestClient(app)


def test_inicio_muestra_el_formulario():
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    # Los 7 días (0..6) y el peso tienen su campo, con los nombres que lee POST /plan
    for d in range(7):
        for s in range(3):
            for campo in ["tipo", "hora", "duracion", "intensidad", "rpe"]:
                assert f'name="{campo}_{d}_{s}"' in respuesta.text
    assert 'name="peso_kg"' in respuesta.text


def test_inicio_muestra_el_aviso():
    respuesta = cliente.get("/")
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


def formulario_semana(peso_kg="70", **cambios):
    """Formulario con la semana entera en descanso (todos los huecos vacíos).
    cambios sobrescribe campos, p. ej. tipo_1_0="partido"."""
    datos = {"peso_kg": peso_kg}
    for d in range(7):
        for s in range(3):
            for campo in ["tipo", "hora", "duracion", "intensidad", "rpe"]:
                datos[f"{campo}_{d}_{s}"] = ""
    datos.update(cambios)
    return datos


def partido(d: int, hora="20:00") -> dict:
    """Campos de un partido en la 1.ª sesión del día d."""
    return {f"tipo_{d}_0": "partido", f"hora_{d}_0": hora,
            f"duracion_{d}_0": "90", f"intensidad_{d}_0": "fuerte"}


def test_plan_martes_partido():
    respuesta = cliente.post("/plan", data=formulario_semana(peso_kg="62", **partido(1)))
    assert respuesta.status_code == 200
    assert "Día antes de partido" in respuesta.text


def test_plan_muestra_los_7_dias():
    respuesta = cliente.post("/plan", data=formulario_semana())
    for nombre in ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]:
        assert nombre in respuesta.text


def test_plan_calcula_los_gramos_con_el_peso():
    # 62 kg y partido el martes: 6-8 g/kg de hidratos -> 62*6=372 y 62*8=496 g.
    # Ese rango lo llevan el partido (martes) y el día antes (lunes): deben salir los 2.
    # Si el lunes se clasificara mal, solo saldría 1 vez y el test fallaría.
    respuesta = cliente.post("/plan", data=formulario_semana(peso_kg="62", **partido(1)))
    assert respuesta.text.count("372–496") == 2


def test_plan_doble_sesion_con_rpe_es_carga_muy_alta():
    # Miércoles: gimnasio suave (por nivel) + pista con RPE 8 (fuerte) -> muy alta.
    datos = formulario_semana(
        tipo_2_0="gimnasio", hora_2_0="10:00", duracion_2_0="45", intensidad_2_0="suave",
        tipo_2_1="pista", hora_2_1="19:00", duracion_2_1="90", rpe_2_1="8",
    )
    respuesta = cliente.post("/plan", data=datos)
    assert respuesta.status_code == 200
    assert "Carga muy alta" in respuesta.text
    # 70 kg x 7-10 g/kg = 490-700 g, solo el miércoles
    assert respuesta.text.count("490–700") == 1


def test_hueco_con_tipo_vacio_se_ignora():
    """Si el tipo está en "—", el resto de campos de ese hueco no cuentan."""
    datos = formulario_semana(hora_0_0="19:00", duracion_0_0="90", intensidad_0_0="fuerte")
    respuesta = cliente.post("/plan", data=datos)
    assert respuesta.status_code == 200
    assert "Carga alta" not in respuesta.text


def test_plan_muestra_el_aviso():
    respuesta = cliente.post("/plan", data=formulario_semana())
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


# --- Sesiones mal rellenadas: leer_semana NUNCA debe dejarlas pasar ---------
# Hoy la ruta responde con un 500; en el paso 5b mostrará un mensaje claro.
# Lo que estos tests garantizan ya es que ningún dato malo llega a clasificarse.

def lunes(**campos) -> dict:
    """Formulario con una sesión el lunes (hueco 0) correcta, cambiando lo que se pase.
    Los nombres son los del formulario: tipo, hora, duracion, intensidad, rpe."""
    sesion = {"tipo": "pista", "hora": "19:00", "duracion": "90", "intensidad": "media", "rpe": ""}
    sesion.update(campos)
    return formulario_semana(**{f"{campo}_0_0": valor for campo, valor in sesion.items()})


def test_lunes_correcto_se_lee():
    """Control: sin cambios, la sesión base es válida (si no, los tests de abajo no prueban nada)."""
    semana = leer_semana(lunes())
    assert len(semana.dias[0].sesiones) == 1


@pytest.mark.parametrize(
    "campos",
    [
        {"hora": ""},                          # sin hora
        {"duracion": ""},                      # sin duración
        {"duracion": "0"},                     # duración 0
        {"duracion": "400"},                   # más de 6 h
        {"duracion": "90.5"},                  # decimales
        {"duracion": "noventa"},               # texto
        {"intensidad": ""},                    # sin intensidad ni RPE
        {"rpe": "7"},                          # intensidad y RPE a la vez
        {"intensidad": "", "rpe": "11"},       # RPE fuera de 1-10
        {"intensidad": "", "rpe": "0"},
        {"intensidad": "brutal"},              # intensidad inventada
        {"tipo": "piscina"},                   # tipo inventado
        {"hora": "25:00"},                     # hora imposible
    ],
)
def test_sesion_mal_rellenada_da_error(campos):
    with pytest.raises(ValidationError):
        leer_semana(lunes(**campos))


def test_dos_sesiones_solapadas_dan_error():
    datos = lunes()
    datos.update({"tipo_0_1": "gimnasio", "hora_0_1": "20:00", "duracion_0_1": "45",
                  "intensidad_0_1": "suave"})
    with pytest.raises(ValidationError, match="se solapan"):
        leer_semana(datos)


@pytest.mark.parametrize("peso", ["", "29", "abc"])
def test_peso_mal_rellenado_da_error(peso):
    datos = lunes()
    datos["peso_kg"] = peso
    with pytest.raises(ValidationError):
        leer_semana(datos)


def test_hueco_fuera_de_rango_se_ignora():
    """Un 4.º hueco (tipo_0_3) añadido a mano desde el navegador no crea una 4.ª sesión."""
    datos = lunes()
    datos.update({"tipo_0_3": "pista", "hora_0_3": "08:00", "duracion_0_3": "60",
                  "intensidad_0_3": "fuerte"})
    assert len(leer_semana(datos).dias[0].sesiones) == 1
