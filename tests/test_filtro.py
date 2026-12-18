import pytest

from app.filtro import PREGUNTAS, ResultadoFiltro, evaluar_filtro

CAMPOS = list(PREGUNTAS)


def respuestas(**cambios) -> dict:
    """Las 4 respuestas en "no" (pasa), cambiando lo que se pase."""
    datos = {campo: "no" for campo in CAMPOS}
    datos.update(cambios)
    return datos


def test_hay_4_preguntas():
    assert CAMPOS == ["filtro_menor", "filtro_alergias", "filtro_medica", "filtro_tca"]


def test_todo_no_pasa():
    assert evaluar_filtro(respuestas()) is ResultadoFiltro.PASA


@pytest.mark.parametrize("campo", CAMPOS)
def test_un_si_bloquea(campo):
    assert evaluar_filtro(respuestas(**{campo: "si"})) is ResultadoFiltro.BLOQUEADO


def test_todo_si_bloquea():
    assert evaluar_filtro({campo: "si" for campo in CAMPOS}) is ResultadoFiltro.BLOQUEADO


@pytest.mark.parametrize("campo", CAMPOS)
def test_falta_una_respuesta_es_incompleto(campo):
    datos = respuestas()
    del datos[campo]
    assert evaluar_filtro(datos) is ResultadoFiltro.INCOMPLETO


def test_formulario_vacio_es_incompleto():
    assert evaluar_filtro({}) is ResultadoFiltro.INCOMPLETO


@pytest.mark.parametrize("valor", ["", "No", "NO", " no", "false", "0", "sí", "quizas"])
def test_valor_raro_no_pasa(valor):
    # Nada que no sea exactamente "no" se da por bueno: falla cerrado.
    assert evaluar_filtro(respuestas(filtro_tca=valor)) is not ResultadoFiltro.PASA


def test_si_bloquea_aunque_falten_otras():
    assert evaluar_filtro({"filtro_alergias": "si"}) is ResultadoFiltro.BLOQUEADO


def test_campo_inventado_no_desactiva_el_filtro():
    datos = respuestas(filtro_menor="si", saltar_filtro="1", filtro_activo="no")
    assert evaluar_filtro(datos) is ResultadoFiltro.BLOQUEADO



# --- Campos repetidos (lo encontró /code-review) ---

class FormularioRepetido(dict):
    """Imita el formulario web: getlist() da todos los valores; get(), solo el último."""

    def getlist(self, campo):
        return self.get_todos(campo)

    def get_todos(self, campo):
        valor = dict.get(self, campo)
        return valor if isinstance(valor, list) else ([] if valor is None else [valor])

    def get(self, campo, defecto=None):
        todos = self.get_todos(campo)
        return todos[-1] if todos else defecto


@pytest.mark.parametrize("campo", CAMPOS)
@pytest.mark.parametrize("repetido", [["si", "no"], ["no", "si"], ["no", "si", "no"]])
def test_un_si_repetido_con_un_no_bloquea(campo, repetido):
    datos = FormularioRepetido(respuestas(**{campo: repetido}))
    assert evaluar_filtro(datos) is ResultadoFiltro.BLOQUEADO


@pytest.mark.parametrize("repetido", [["no", "no"], ["no", ""], ["no", "quizas"]])
def test_dos_valores_sin_si_no_pasan(repetido):
    datos = FormularioRepetido(respuestas(filtro_tca=repetido))
    assert evaluar_filtro(datos) is ResultadoFiltro.INCOMPLETO
