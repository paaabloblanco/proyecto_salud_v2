"""Punto de entrada de la aplicación web.

Arranque en local:  uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.calendario import clasificar_semana
from app.modelos import Dia, Semana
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


@app.post("/plan", response_class=HTMLResponse)
async def datos_form(request: Request):
    """Recibe la semana del formulario y muestra los objetivos de cada día."""
    formulario = await request.form()
    dias = []
    for i in range(7):
        dias.append(Dia(actividad=formulario.get(f"actividad_{i}"),
                        hora=formulario.get(f"hora_{i}") or None))
    semana = Semana(dias=dias, peso_kg=formulario.get("peso_kg"))

    objetivos = []
    tipos_dias_orden = clasificar_semana(semana)
    for i in range(7):
        objetivos.append(
            REGLAS_POR_DIA[tipos_dias_orden[i]].calcular_gramos(semana.peso_kg, tipos_dias_orden[i])
        )
    return plantillas.TemplateResponse(request, "resultados.html",
                                       {"semana": semana, "objetivos": objetivos})
