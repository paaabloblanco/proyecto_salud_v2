"""Punto de entrada de la aplicación web.

Arranque en local:  uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.filtro import PREGUNTAS, ResultadoFiltro, evaluar_filtro
from app.formulario import datos_semana, mensajes_de_error
from app.hidratacion import BASE_DIARIA, hidratacion_dia
from app.ia import ErrorIA
from app.modelos import Semana
from app.planificador import calcular_objetivos, planificar
from app.verificacion import NOMBRES_DIAS

app = FastAPI(title="Planificador de comidas para futsal")

# Ruta absoluta a app/templates, calculada desde este archivo: así funciona
# aunque uvicorn o pytest se lancen desde otra carpeta.
CARPETA_PLANTILLAS = Path(__file__).parent / "templates"
plantillas = Jinja2Templates(directory=CARPETA_PLANTILLAS)
# Disponibles en todas las plantillas, para no repetirlos en cada una.
plantillas.env.globals["NOMBRES_DIAS"] = [nombre.capitalize() for nombre in NOMBRES_DIAS]
plantillas.env.globals["ETIQUETAS_TIPO_DIA"] = {
    "partido": "Partido",
    "dia_antes_partido": "Día antes de partido",
    "carga_muy_alta": "Carga muy alta",
    "carga_alta": "Carga alta",
    "carga_media": "Carga media",
    "carga_baja": "Carga baja",
    "descanso": "Descanso",
}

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


def comprobar_peticion(request: Request, formulario, escrito: dict):
    """Filtro de seguridad + validación de la semana. Se usa en CADA ruta que genera algo,
    porque los campos (también los ocultos) los puede cambiar cualquiera desde el navegador.

    Devuelve (semana, None) si todo está bien, o (None, respuesta) con la página que toca.
    """
    # 1. Filtro de seguridad, SIEMPRE antes que nada.
    resultado = evaluar_filtro(formulario)
    if resultado is ResultadoFiltro.BLOQUEADO:
        return None, plantillas.TemplateResponse(request, "profesional.html")
    if resultado is ResultadoFiltro.INCOMPLETO:
        return None, mostrar_formulario(request, escrito, [MENSAJE_FILTRO_INCOMPLETO], status_code=422)

    # 2. Semana: si algo está mal, se vuelve al formulario con mensajes claros.
    datos, huecos = datos_semana(formulario)
    try:
        return Semana.model_validate(datos), None
    except ValidationError as error:
        return None, mostrar_formulario(request, escrito, mensajes_de_error(error, huecos), status_code=422)


async def leer_formulario(request: Request):
    formulario = await request.form()
    # dict normal para las plantillas: solo hace falta un valor por campo.
    escrito = {clave: str(valor) for clave, valor in formulario.items()}
    return formulario, escrito


@app.post("/plan", response_class=HTMLResponse)
async def datos_form(request: Request):
    """Recibe la semana del formulario y muestra los objetivos de cada día."""
    formulario, escrito = await leer_formulario(request)
    semana, respuesta = comprobar_peticion(request, formulario, escrito)
    if respuesta is not None:
        return respuesta

    # 3. Objetivos e hidratación.
    return plantillas.TemplateResponse(request, "resultados.html", {
        "semana": semana,
        "objetivos": calcular_objetivos(semana),
        "hidratacion": [hidratacion_dia(dia, semana.peso_kg) for dia in semana.dias],
        "base_diaria": BASE_DIARIA,
        "escrito": escrito,
    })


@app.post("/plan/comidas", response_class=HTMLResponse)
async def plan_comidas(request: Request):
    """Pide el plan de comidas a la IA. La semana llega en campos ocultos: se revalida todo."""
    formulario, escrito = await leer_formulario(request)
    semana, respuesta = comprobar_peticion(request, formulario, escrito)
    if respuesta is not None:
        return respuesta

    contexto = {"semana": semana, "escrito": escrito}
    try:
        # generar_plan espera a la IA durante minutos SIN await (es código normal, no async).
        # run_in_threadpool lo ejecuta en otro hilo: mientras, el servidor sigue atendiendo.
        objetivos, plan = await run_in_threadpool(planificar, semana, [])
    except ErrorIA as error:
        contexto |= {"error": str(error), "objetivos": calcular_objetivos(semana)}
        return plantillas.TemplateResponse(request, "plan.html", contexto, status_code=503)
    contexto |= {"objetivos": objetivos, "plan": plan}
    return plantillas.TemplateResponse(request, "plan.html", contexto)
