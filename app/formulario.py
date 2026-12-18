"""Lectura del formulario de la semana y mensajes de error para el jugador.

Cada sesión usa los campos <campo>_<día>_<sesión>, p. ej. tipo_0_1 = lunes, 2.ª sesión.
Un hueco con el tipo vacío es "sin sesión" y se salta. Los campos vacíos pasan a None
con `or None`, para que Pydantic los trate como "no dado".
"""

from pydantic import ValidationError

from app.filtro import PREGUNTAS
from app.modelos import Semana

MAX_SESIONES_POR_DIA = 3
CAMPOS_SESION = ["tipo", "hora", "duracion", "intensidad", "rpe"]
# Lista CERRADA de campos que se reenvían ocultos de una página a otra. Cualquier otro campo
# que llegue del navegador se descarta: así nadie puede colar datos que viajen con el plan.
CAMPOS_SEMANA = (
    ["peso_kg", *PREGUNTAS]
    + [f"{c}_{d}_{s}" for d in range(7) for s in range(MAX_SESIONES_POR_DIA) for c in CAMPOS_SESION]
)
CAMPO_RECHAZADO = "rechazado"   # puede repetirse: un valor por alimento quitado
NOMBRES_DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]

# Mensajes por campo de la sesión (los de Pydantic salen en inglés y son técnicos).
MENSAJES_CAMPO = {
    "tipo": "el tipo de sesión no es válido.",
    "hora": "falta la hora o no es válida.",
    "duracion_min": "la duración debe ser un número entero de 1 a 360 minutos.",
    "intensidad": "la intensidad no es válida.",
    "rpe": "el RPE debe ser un número entero de 1 a 10.",
}
MENSAJE_PESO = "El peso debe ser un número entre 30 y 200 kg."


def datos_semana(formulario) -> tuple[dict, list[list[int]]]:
    """Pasa el formulario a un dict con la forma de Semana, sin validar todavía.

    Devuelve también, para cada día, qué huecos del formulario se usaron: así un error
    en la sesión n.º 0 de la lista se puede atribuir al hueco real (p. ej. el 2.º).
    """
    dias = []
    huecos = []
    for d in range(7):
        sesiones = []
        usados = []
        for s in range(MAX_SESIONES_POR_DIA):
            if not formulario.get(f"tipo_{d}_{s}"):
                continue
            sesiones.append({
                "tipo": formulario.get(f"tipo_{d}_{s}"),
                "hora": formulario.get(f"hora_{d}_{s}") or None,
                "duracion_min": formulario.get(f"duracion_{d}_{s}") or None,
                "intensidad": formulario.get(f"intensidad_{d}_{s}") or None,
                "rpe": formulario.get(f"rpe_{d}_{s}") or None,
            })
            usados.append(s)
        dias.append({"sesiones": sesiones})
        huecos.append(usados)
    return {"dias": dias, "peso_kg": formulario.get("peso_kg") or None}, huecos


def leer_semana(formulario) -> Semana:
    """Convierte el formulario en una Semana validada. Lanza ValidationError si algo está mal."""
    datos, _ = datos_semana(formulario)
    return Semana.model_validate(datos)


def mensaje_de_validador(error: dict) -> str:
    """Texto de nuestros model_validator: Pydantic le pone delante "Value error, "."""
    return error["msg"].removeprefix("Value error, ")


def mensajes_de_error(error: ValidationError, huecos: list[list[int]]) -> list[str]:
    """Traduce los errores de Pydantic a frases para el jugador, sin repetirlas."""
    mensajes = []
    for e in error.errors():
        loc = e["loc"]
        if loc[0] == "peso_kg":
            texto = MENSAJE_PESO
        elif loc[0] == "dias" and len(loc) >= 2:
            dia = NOMBRES_DIAS[loc[1]]
            if len(loc) >= 4 and loc[2] == "sesiones":
                hueco = huecos[loc[1]][loc[3]] + 1
                if len(loc) >= 5 and loc[4] in MENSAJES_CAMPO:
                    texto = f"{dia}, sesión {hueco}: {MENSAJES_CAMPO[loc[4]]}"
                else:
                    texto = f"{dia}, sesión {hueco}: {mensaje_de_validador(e)}."
            else:
                texto = f"{dia}: {mensaje_de_validador(e)}."
        else:
            texto = "Hay un dato del formulario que no es válido."
        if texto not in mensajes:
            mensajes.append(texto)
    return mensajes


def campos_semana(formulario) -> dict[str, str]:
    """Solo los campos de CAMPOS_SEMANA, como texto. Es lo que se reenvía oculto.
    No valida ni recorta (recortar podría convertir un valor malo en uno válido): eso lo
    hacen el filtro y Semana, en cada petición."""
    return {
        campo: str(formulario.get(campo))
        for campo in CAMPOS_SEMANA
        if formulario.get(campo) is not None
    }


def leer_rechazados(formulario) -> list[str]:
    """Ids de los alimentos que el jugador ha quitado, sin repetir y en el orden en que llegan.
    No comprueba que existan: eso lo hace planificar() contra el catálogo."""
    return list(dict.fromkeys(str(v) for v in formulario.getlist(CAMPO_RECHAZADO)))
