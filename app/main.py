"""Punto de entrada de la aplicación web.

Arranque en local:  uvicorn app.main:app --reload
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.concurrency import run_in_threadpool
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app.catalogo import Peso, cargar_catalogo
from app.filtro import PREGUNTAS, ResultadoFiltro, evaluar_filtro
from app.formulario import CAMPO_RECHAZADO, campos_semana, datos_semana, leer_rechazados, mensajes_de_error
from app.hidratacion import BASE_DIARIA, hidratacion_dia
from app.modelos import Semana
from app.pesaje import MENSAJES_PESAJE, EntradaPesaje, calcular_pesaje, leer_pesaje
from app.montador import DiaImposible
from app.planificador import RechazoNoValido, calcular_objetivos, planificar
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
plantillas.env.globals["PESO_COCINADO"] = Peso.COCINADO
plantillas.env.globals["CAMPO_RECHAZADO"] = CAMPO_RECHAZADO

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
    # Solo los campos conocidos (lista cerrada): es lo que se reenvía en campos ocultos.
    return formulario, campos_semana(formulario)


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
    """Monta el plan con el catálogo, sin los alimentos rechazados. La semana y los rechazados
    llegan en campos del formulario: se revalida todo en cada petición."""
    formulario, escrito = await leer_formulario(request)
    semana, respuesta = comprobar_peticion(request, formulario, escrito)
    if respuesta is not None:
        return respuesta

    rechazados = leer_rechazados(formulario)
    contexto = {"semana": semana, "escrito": escrito}
    try:
        # Tarda ~1 s (prueba muchas combinaciones). run_in_threadpool lo ejecuta en otro hilo:
        # mientras, el servidor sigue atendiendo a los demás.
        resultado = await run_in_threadpool(planificar, semana, rechazados)
    except RechazoNoValido as error:
        # No se reenvían los rechazados: alguno es inventado. Se empieza sin quitar nada.
        contexto |= {"error": str(error), "quitados": []}
        return plantillas.TemplateResponse(request, "plan.html", contexto, status_code=422)
    except DiaImposible as error:
        quitados = [cargar_catalogo().alimento(i) for i in rechazados]   # ya comprobados
        if quitados:
            consejo = "Prueba a recuperar alguno de los alimentos que has quitado."
        else:
            # Sin rechazados, reintentar daría lo mismo: es un límite del catálogo actual.
            consejo = "Con los platos del catálogo actual no se puede cumplir ese día. Prueba a cambiar la semana."
        contexto |= {"error": f"{error} {consejo}", "quitados": quitados, "sin_reintento": not quitados}
        return plantillas.TemplateResponse(request, "plan.html", contexto, status_code=422)
    contexto |= {"resultado": resultado, "por_nombre": {a.nombre: a for a in resultado.alimentos}}
    return plantillas.TemplateResponse(request, "plan.html", contexto)


# --- Calculadora de pesaje (página aparte) ---

@app.get("/pesaje", response_class=HTMLResponse)
def pesaje_formulario(request: Request):
    return plantillas.TemplateResponse(request, "pesaje.html", {"datos": {}, "errores": [], "preguntas": PREGUNTAS})


@app.post("/pesaje", response_class=HTMLResponse)
async def pesaje_calcular(request: Request):
    """Sudor perdido y cuánto reponer. Pasa por el filtro de seguridad, como el plan: da una
    cifra de líquido e invita a pesarse (decisiones.md, 2026-12-17). Todo se valida en el servidor."""
    formulario = await request.form()
    datos = leer_pesaje(formulario)
    escrito = {k: v for k, v in datos.items() if v is not None}
    escrito |= {campo: str(formulario.get(campo)) for campo in PREGUNTAS if formulario.get(campo) is not None}

    def pagina(errores, status_code=200, **extra):
        contexto = {"datos": escrito, "errores": errores, "preguntas": PREGUNTAS} | extra
        return plantillas.TemplateResponse(request, "pesaje.html", contexto, status_code=status_code)

    # 1. Filtro de seguridad, SIEMPRE antes que nada.
    resultado = evaluar_filtro(formulario)
    if resultado is ResultadoFiltro.BLOQUEADO:
        return plantillas.TemplateResponse(request, "profesional.html")
    if resultado is ResultadoFiltro.INCOMPLETO:
        return pagina([MENSAJE_FILTRO_INCOMPLETO], status_code=422)
    try:
        entrada = EntradaPesaje.model_validate(datos)
    except ValidationError as error:
        errores = []
        for e in error.errors():
            campo = e["loc"][0] if e["loc"] else None
            texto = MENSAJES_PESAJE.get(campo) or e["msg"].removeprefix("Value error, ") + "."
            if texto not in errores:
                errores.append(texto)
        return pagina(errores, status_code=422)
    return pagina([], resultado=calcular_pesaje(entrada))
