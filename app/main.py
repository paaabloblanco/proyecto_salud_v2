"""Punto de entrada de la aplicación web.

Arranque en local:  uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.calendario import clasificar_semana
from app.modelos import Dia, Semana, Sesion
from app.reglas import REGLAS_POR_DIA

app = FastAPI(title="Planificador de comidas para futsal")

# Ruta absoluta a app/templates, calculada desde este archivo: así funciona
# aunque uvicorn o pytest se lancen desde otra carpeta.
CARPETA_PLANTILLAS = Path(__file__).parent / "templates"
plantillas = Jinja2Templates(directory=CARPETA_PLANTILLAS)


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    """Muestra el formulario de la semana."""
    return plantillas.TemplateResponse(request, "formulario.html")


MAX_SESIONES_POR_DIA = 3


def leer_semana(formulario) -> Semana:
    """Convierte los campos del formulario en una Semana validada.

    Cada sesión usa los campos <campo>_<día>_<sesión>, p. ej. tipo_0_1 = lunes, 2.ª sesión.
    Un hueco con el tipo vacío es "sin sesión" y se salta. Los campos vacíos pasan a None
    con `or None`, para que Pydantic los trate como "no dado".
    """
    dias = []
    for d in range(7):
        sesiones = []
        for s in range(MAX_SESIONES_POR_DIA):
            tipo = formulario.get(f"tipo_{d}_{s}")
            if not tipo:
                continue
            sesiones.append(Sesion(
                tipo=tipo,
                hora=formulario.get(f"hora_{d}_{s}") or None,
                duracion_min=formulario.get(f"duracion_{d}_{s}") or None,
                intensidad=formulario.get(f"intensidad_{d}_{s}") or None,
                rpe=formulario.get(f"rpe_{d}_{s}") or None,
            ))
        dias.append(Dia(sesiones=sesiones))
    return Semana(dias=dias, peso_kg=formulario.get("peso_kg"))


@app.post("/plan", response_class=HTMLResponse)
async def datos_form(request: Request):
    """Recibe la semana del formulario y muestra los objetivos de cada día."""
    formulario = await request.form()
    semana = leer_semana(formulario)

    objetivos = []
    tipos_dias_orden = clasificar_semana(semana)
    for i in range(7):
        objetivos.append(
            REGLAS_POR_DIA[tipos_dias_orden[i]].calcular_gramos(semana.peso_kg, tipos_dias_orden[i])
        )
    return plantillas.TemplateResponse(request, "resultados.html",
                                       {"semana": semana, "objetivos": objetivos})
