from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)


def test_inicio_muestra_el_formulario():
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "text/html" in respuesta.headers["content-type"]
    # Los 7 días (0..6) y el peso tienen su campo, con los nombres que lee POST /plan
    for i in range(7):
        assert f'name="actividad_{i}"' in respuesta.text
        assert f'name="hora_{i}"' in respuesta.text
    assert 'name="peso_kg"' in respuesta.text


def test_inicio_muestra_el_aviso():
    respuesta = cliente.get("/")
    assert "no sustituye a un dietista-nutricionista" in respuesta.text


def test_plan_martes_partido():
    data = {"peso_kg": "62"}
    for i in range(7):
        data[f"actividad_{i}"] = "descanso"
        data[f"hora_{i}"] = ""

    data["actividad_1"] = "partido"
    data["hora_1"] = "20:00"

    respuesta = cliente.post("/plan", data=data)

    assert respuesta.status_code == 200
    assert "Día antes de partido" in respuesta.text

def formulario_semana(peso_kg="70", **cambios):
    """Formulario con la semana entera en descanso; cambios sobrescribe campos."""
    datos = {"peso_kg": peso_kg}
    for i in range(7):
        datos[f"actividad_{i}"] = "descanso"
        datos[f"hora_{i}"] = ""
    datos.update(cambios)
    return datos


def test_plan_muestra_los_7_dias():
    respuesta = cliente.post("/plan", data=formulario_semana())
    for nombre in ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]:
        assert nombre in respuesta.text


def test_plan_calcula_los_gramos_con_el_peso():
    # 62 kg y partido el martes: 6-8 g/kg de hidratos -> 62*6=372 y 62*8=496 g.
    # Ese rango lo llevan el partido (martes) y el día antes (lunes): deben salir los 2.
    # Si el lunes se clasificara mal, solo saldría 1 vez y el test fallaría.
    datos = formulario_semana(peso_kg="62", actividad_1="partido", hora_1="20:00")
    respuesta = cliente.post("/plan", data=datos)
    assert respuesta.text.count("372–496") == 2


def test_plan_muestra_el_aviso():
    respuesta = cliente.post("/plan", data=formulario_semana())
    assert "no sustituye a un dietista-nutricionista" in respuesta.text

