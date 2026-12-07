"""Punto de entrada de la aplicación web.

Arranque en local:  uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.calendario import clasificar_semana
from app.filtro import PREGUNTAS, ResultadoFiltro, evaluar_filtro
from app.formulario import datos_semana, mensajes_de_error
from app.hidratacion import BASE_DIARIA, hidratacion_dia
from app.modelos import Semana
from app.reglas import REGLAS_POR_DIA

app = FastAPI(title="Planificador de comidas para futsal")

# Ruta absoluta a app/templates, calculada desde este archivo: así funciona
# aunque uvicorn o pytest se lancen desde otra carpeta.
CARPETA_PLANTILLAS = Path(__file__).parent / "templates"
plantillas = Jinja2Templates(directory=CARPETA_PLANTILLAS)

MENSAJE_FILTRO_INCOMPLETO = "Responde las 4 preguntas de seguridad antes de continuar."


def mostrar_formulario(request: Request, datos=None, errores=None, status_code=200):
    """Pinta el formulario. Si viene de un error, rellena lo que el jugador ya había escrito."""
    return plantillas.TemplateResponse(
        request,
        "formulario.html",
        {"datos": datos or {}, "errores": errores or [], "preguntas": PREGUNTAS},
        status_code=status_code,
    )


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    """Muestra el formulario de la semana."""
    return mostrar_formulario(request)


@app.post("/plan", response_class=HTMLResponse)
async def datos_form(request: Request):
    """Recibe la semana del formulario y muestra los objetivos de cada día."""
    formulario = await request.form()
    # dict normal para la plantilla: solo hace falta un valor por campo.
    escrito = {clave: str(valor) for clave, valor in formulario.items()}

    # 1. Filtro de seguridad, SIEMPRE antes que nada.
    resultado = evaluar_filtro(formulario)
    if resultado is ResultadoFiltro.BLOQUEADO:
        return plantillas.TemplateResponse(request, "profesional.html")
    if resultado is ResultadoFiltro.INCOMPLETO:
        return mostrar_formulario(request, escrito, [MENSAJE_FILTRO_INCOMPLETO], status_code=422)

    # 2. Semana: si algo está mal, se vuelve al formulario con mensajes claros.
    datos, huecos = datos_semana(formulario)
    try:
        semana = Semana.model_validate(datos)
    except ValidationError as error:
        return mostrar_formulario(request, escrito, mensajes_de_error(error, huecos), status_code=422)

    # 3. Clasificación, objetivos e hidratación.
    tipos = clasificar_semana(semana)
    objetivos = [REGLAS_POR_DIA[tipo].calcular_gramos(semana.peso_kg, tipo) for tipo in tipos]
    hidratacion = [hidratacion_dia(dia, semana.peso_kg) for dia in semana.dias]
    return plantillas.TemplateResponse(request, "resultados.html", {
        "semana": semana,
        "objetivos": objetivos,
        "hidratacion": hidratacion,
        "base_diaria": BASE_DIARIA,
    })
