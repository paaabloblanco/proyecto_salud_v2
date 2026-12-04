import pytest
from pydantic import ValidationError
from app.modelos import Dia, Semana, TipoSesion
from tests.ayudas import sesion


def semana_valida() -> dict:
    """Devuelve los datos de una semana correcta.
    Cada test copia esto y cambia solo lo que quiere romper."""
    return {
        "dias": [
            {"sesiones": [sesion(intensidad="fuerte")]},                        # lunes
            {"sesiones": []},                                                   # martes
            {"sesiones": [sesion("gimnasio", "10:00"), sesion(hora="19:00")]},  # miércoles
            {"sesiones": []},                                                   # jueves
            {"sesiones": [sesion(intensidad="suave")]},                         # viernes
            {"sesiones": [sesion("partido", "11:00", intensidad="fuerte")]},               # sábado
            {},                                                                 # domingo: sin "sesiones" = descanso
        ],
        "peso_kg": 70,
    }


def test_semana_valida_se_crea():
    datos = semana_valida()                    # preparar
    semana = Semana(**datos)                   # actuar
    assert len(semana.dias) == 7               # comprobar
    assert semana.dias[5].sesiones[0].tipo is TipoSesion.PARTIDO
    assert semana.dias[6].sesiones == []       # día sin la clave -> lista vacía


def test_sesion_rota_hace_fallar_la_semana():
    """El error de una Sesion sube hasta Dia y hasta Semana."""
    datos = semana_valida()
    datos["dias"][0]["sesiones"][0]["tipo"] = "siesta"     # rompemos solo el lunes
    with pytest.raises(ValidationError):
        Semana(**datos)

def test_semana_6_dias():
    datos = semana_valida()
    datos["dias"].pop()
    with pytest.raises(ValidationError):
        Semana(**datos)

def test_semana_8_dias():
    datos = semana_valida()
    datos["dias"].append({"sesiones": []})
    with pytest.raises(ValidationError):
            Semana(**datos)


# --- Peso ---------------------------------------------------------------
# parametrize ejecuta el mismo test una vez por cada valor de la lista.

@pytest.mark.parametrize("peso", [29.9, 0, -5, 200.1])
def test_peso_fuera_de_limites_falla(peso):
    datos = semana_valida()
    datos["peso_kg"] = peso
    with pytest.raises(ValidationError):
        Semana(**datos)


@pytest.mark.parametrize("peso", [30, 200])
def test_peso_justo_en_el_limite_pasa(peso):
    datos = semana_valida()
    datos["peso_kg"] = peso
    semana = Semana(**datos)
    assert semana.peso_kg == peso


# --- Dia: de 0 a 3 sesiones que no se solapen ----------------------------

def test_dia_sin_sesiones_es_valido():
    assert Dia(sesiones=[]).sesiones == []


def test_dia_con_3_sesiones_pasa():
    dia = Dia(sesiones=[sesion(hora="09:00"), sesion(hora="13:00"), sesion(hora="19:00")])
    assert len(dia.sesiones) == 3


def test_dia_con_4_sesiones_falla():
    horas = ["08:00", "11:00", "15:00", "19:00"]
    with pytest.raises(ValidationError):
        Dia(sesiones=[sesion(hora=h) for h in horas])


def test_dos_sesiones_a_la_misma_hora_fallan():
    with pytest.raises(ValidationError, match="se solapan"):
        Dia(sesiones=[sesion("gimnasio", "19:00"), sesion("pista", "19:00")])


def test_misma_hora_escrita_distinta_tambien_falla():
    """"19:00" y "19:00:00" son la misma hora una vez convertidas a time."""
    with pytest.raises(ValidationError, match="se solapan"):
        Dia(sesiones=[sesion(hora="19:00"), sesion(hora="19:00:00")])


def test_sesiones_solapadas_fallan():
    # 19:00 + 90 min acaba a las 20:30; la de las 20:00 empieza antes.
    with pytest.raises(ValidationError, match="se solapan"):
        Dia(sesiones=[sesion(hora="19:00"), sesion(hora="20:00")])


def test_solape_detectado_aunque_vengan_desordenadas():
    with pytest.raises(ValidationError, match="se solapan"):
        Dia(sesiones=[sesion(hora="20:00"), sesion(hora="19:00")])


def test_sesion_que_empieza_justo_al_acabar_la_anterior_pasa():
    # 19:00 + 90 min = 20:30: la siguiente puede empezar a las 20:30.
    dia = Dia(sesiones=[sesion(hora="19:00"), sesion(hora="20:30")])
    assert len(dia.sesiones) == 2


def test_un_minuto_de_solape_falla():
    with pytest.raises(ValidationError, match="se solapan"):
        Dia(sesiones=[sesion(hora="19:00"), sesion(hora="20:29")])


def test_tres_sesiones_seguidas_sin_solape_pasan():
    """Ordenadas, basta comparar cada una con la siguiente: si 1 no pisa a 2
    y 2 no pisa a 3, 1 tampoco pisa a 3."""
    dia = Dia(sesiones=[sesion(hora="09:00"), sesion(hora="10:30"), sesion(hora="12:00")])
    assert len(dia.sesiones) == 3
