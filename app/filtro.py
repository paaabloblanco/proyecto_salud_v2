"""Filtro de seguridad: se ejecuta en el servidor antes de cada generación y regeneración.

Si el jugador es menor de 18 años o declara alergias o intolerancias, una condición
médica que afecte a la alimentación o un trastorno de la conducta alimentaria, no se
genera plan y se le recomienda acudir a un profesional (CLAUDE.md, límites de seguridad).

Falla cerrado: solo pasa si las 4 respuestas son exactamente "no". Una respuesta que
falta o tiene un valor raro (formulario manipulado) nunca se da por buena.
"""

from enum import StrEnum

# Campo del formulario -> pregunta que ve el jugador.
PREGUNTAS = {
    "filtro_menor": "¿Tienes menos de 18 años?",
    "filtro_alergias": "¿Tienes alguna alergia o intolerancia alimentaria?",
    "filtro_medica": (
        "¿Tienes alguna condición médica que afecte a tu alimentación "
        "(celiaquía, diabetes, enfermedad renal o digestiva…)?"
    ),
    "filtro_tca": "¿Tienes o has tenido un trastorno de la conducta alimentaria?",
}

SI = "si"
NO = "no"


class ResultadoFiltro(StrEnum):
    PASA = "pasa"
    BLOQUEADO = "bloqueado"      # alguna respuesta es "sí": no hay plan
    INCOMPLETO = "incompleto"    # falta alguna respuesta o es un valor raro


def valores(formulario, campo: str) -> list:
    """TODOS los valores de un campo. Un formulario puede repetir un campo
    (filtro_alergias=si&filtro_alergias=no) y get() solo devuelve el último: el "sí" se
    perdería. Los formularios web tienen getlist(); un dict normal (tests), solo get()."""
    if hasattr(formulario, "getlist"):
        return list(formulario.getlist(campo))
    valor = formulario.get(campo)
    return [] if valor is None else [valor]


def evaluar_filtro(formulario) -> ResultadoFiltro:
    """Evalúa las 4 respuestas. Un "sí" bloquea aunque falten otras respuestas o vaya
    acompañado de un "no" en el mismo campo. Solo pasa con exactamente un "no" por pregunta."""
    respuestas = [valores(formulario, campo) for campo in PREGUNTAS]
    if any(SI in lista for lista in respuestas):
        return ResultadoFiltro.BLOQUEADO
    if all(lista == [NO] for lista in respuestas):
        return ResultadoFiltro.PASA
    return ResultadoFiltro.INCOMPLETO
