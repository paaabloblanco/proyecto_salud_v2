from datetime import time

import pytest

from app.catalogo import Momento
from app.horario import (
    FRANJAS, FIN_CENA_TRAS_PARTIDO, HABITUAL, HORARIO_HABITUAL, SEPARACION_MIN, a_hora,
    colocar_horas, texto_duracion,
)
from app.modelos import Dia, Sesion, minuto_del_dia
from tests.ayudas import sesion

D, C, M, CE = Momento.DESAYUNO, Momento.COMIDA, Momento.MERIENDA, Momento.CENA


def ses(*args, **kwargs) -> Sesion:
    """Como sesion() de ayudas.py, pero ya convertida en Sesion."""
    return Sesion(**sesion(*args, **kwargs))


def partido(h, m=0, duracion=90):
    return ses("partido", time(h, m), duracion, "fuerte")


def minutos(t: time) -> float:
    return minuto_del_dia(t)


def horario(*sesiones):
    return colocar_horas(Dia(sesiones=list(sesiones)))


# Días de todo tipo para las comprobaciones que valen siempre.
DIAS_VARIADOS = [
    [],
    [partido(8, 0, 60)],
    [partido(10)],
    [partido(12)],
    [partido(18)],
    [partido(21, 30)],
    [partido(22)],
    [ses("pista", time(13, 30), 90, "media")],
    [ses("gimnasio", time(10), 60, "fuerte"), ses("pista", time(19), 90, "fuerte")],
    [ses("pista", time(7), 60, "suave"), ses("gimnasio", time(12), 60, "media"),
     ses("pista", time(20), 90, "fuerte")],
    # Días con pocos huecos (los encontró /code-review): los extras caían en una sesión.
    [ses("gimnasio", time(10, 30), 60, "media"), ses("gimnasio", time(15, 30), 60, "media"),
     ses("gimnasio", time(18), 120, "media")],
    [partido(10), ses("gimnasio", time(13, 30), 60, "media"), partido(20, 30)],
]
# Cada horario se calcula una sola vez (tarda ~0,1 s) y lo comparten los tests de abajo.
CASOS = [(dia, colocar_horas(Dia(sesiones=dia))) for dia in DIAS_VARIADOS]


# --- texto_duracion ---

@pytest.mark.parametrize("minutos_, texto", [(0, "0 min"), (45, "45 min"), (60, "1 h"),
                                            (120, "2 h"), (135, "2 h 15 min")])
def test_texto_duracion(minutos_, texto):
    assert texto_duracion(minutos_) == texto


# --- día sin sesiones ---

def test_descanso_deja_el_horario_habitual_sin_motivos():
    h = horario()
    assert h.horas == {m: a_hora(t) for m, t in HABITUAL.items()}
    assert h.extras == [time(11), time(23, 15)]
    assert h.motivos == [] and h.avisos == []
    assert h == HORARIO_HABITUAL


def test_sesion_suave_que_no_choca_no_mueve_nada():
    h = horario(ses("pista", time(19), 60, "suave"))
    assert h == HORARIO_HABITUAL


# --- comida previa al partido (V17) ---

def test_partido_por_la_tarde_tiene_comida_previa_3_a_4_h_antes():
    h = horario(partido(18))
    margenes = [minutos(time(18)) - minutos(t) for t in h.horas.values() if t < time(18)]
    assert any(180 <= m <= 240 for m in margenes)
    assert h.avisos == []
    assert any("antes del partido de las 18:00" in m for m in h.motivos)


@pytest.mark.parametrize("dia, h", CASOS)
def test_nunca_se_come_en_la_ultima_hora_antes_de_un_partido(dia, h):
    for s in dia:
        if s.tipo == "partido":
            inicio = minutos(s.hora)
            for t in list(h.horas.values()) + h.extras:
                assert not inicio - 60 < minutos(t) < inicio


def test_partido_temprano_avisa_de_que_no_caben_3_h():
    h = horario(partido(10))
    assert h.horas[D] == time(7, 30)   # lo más pronto posible, nunca a las 7:00
    assert any("lo recomendado es comer 3-4 h antes" in a for a in h.avisos)


def test_partido_a_primera_hora_no_tiene_comida_previa_y_lo_dice():
    h = horario(partido(8, 0, 60))
    assert h.horas[D] >= time(9)       # el desayuno pasa a después del partido
    assert any("No cabe una comida al menos 1 h antes" in a for a in h.avisos)


# --- recuperación (V18) ---

def test_recuperacion_en_las_2_h_siguientes_al_partido():
    h = horario(partido(18))        # acaba a las 19:30
    despues = [minutos(t) for t in h.horas.values() if t >= time(19, 30)]
    assert min(despues) - minutos(time(19, 30)) <= 120


def test_sesion_fuerte_tambien_pide_recuperacion():
    h = horario(ses("gimnasio", time(10), 60, "fuerte"))
    despues = [minutos(t) for t in h.horas.values() if t >= time(11)]
    assert min(despues) - minutos(time(11)) <= 120
    assert any("sesión fuerte" in m for m in h.motivos)


def test_partido_de_noche_alarga_la_cena_hasta_las_23_45():
    h = horario(partido(22))        # acaba a las 23:30
    assert time(23, 30) <= h.horas[CE] <= a_hora(FIN_CENA_TRAS_PARTIDO)
    assert h.avisos == []


def test_entreno_de_noche_no_alarga_la_cena_y_avisa():
    h = horario(ses("pista", time(22), 90, "fuerte"))   # solo el partido alarga la cena
    assert h.horas[CE] <= time(23)
    assert any("No queda ninguna comida después" in a for a in h.avisos)


# --- choques con sesiones ---

def test_comida_no_cae_dentro_de_una_sesion_y_se_explica():
    h = horario(ses("pista", time(13, 30), 90, "media"))
    assert not time(13, 30) <= h.horas[C] < time(15)
    assert any(m.startswith(f"Comida a las {h.horas[C]:%H:%M}") for m in h.motivos)


def test_dia_imposible_devuelve_horario_con_avisos():
    # Sesiones de 7:00 a 1:00: no hay hueco para nada, pero nunca se lanza un error.
    h = horario(ses("pista", time(7), 360, "media"), ses("pista", time(13), 360, "media"),
                ses("pista", time(19), 360, "media"))
    assert len(h.horas) == 4
    assert any("coincide con" in a for a in h.avisos)


# --- lo que se cumple siempre ---

@pytest.mark.parametrize("dia, h", CASOS)
def test_cada_comida_dentro_de_su_franja_y_en_orden(dia, h):
    for momento, t in h.horas.items():
        inicio, fin = FRANJAS[momento]
        fin = max(fin, FIN_CENA_TRAS_PARTIDO) if momento is CE else fin
        assert inicio <= minutos(t) <= fin
    assert list(h.horas.values()) == sorted(h.horas.values())


@pytest.mark.parametrize("dia, h", CASOS)
def test_al_menos_2_h_entre_comidas_principales(dia, h):
    horas = [minutos(t) for t in h.horas.values()]
    assert all(b - a >= SEPARACION_MIN for a, b in zip(horas, horas[1:]))


@pytest.mark.parametrize("dia, h", CASOS)
def test_ninguna_comida_ni_extra_dentro_de_una_sesion(dia, h):
    for s in dia:
        inicio = minutos(s.hora)
        for t in list(h.horas.values()) + h.extras:
            assert not inicio <= minutos(t) < inicio + s.duracion_min


@pytest.mark.parametrize("dia, h", CASOS)
def test_toda_comida_movida_tiene_su_porque(dia, h):
    textos = h.motivos + h.avisos
    for momento, t in h.horas.items():
        if minutos(t) != HABITUAL[momento]:
            assert any(x.startswith(f"{momento.capitalize()} a las {t:%H:%M}") for x in textos)


@pytest.mark.parametrize("dia, h", CASOS)
def test_como_mucho_dos_extras_separados_de_todo(dia, h):
    assert len(h.extras) <= 2
    assert len(set(h.extras)) == len(h.extras)
    principales = list(h.horas.values())
    for i, extra in enumerate(h.extras):
        if extra in principales:
            continue   # 3.ª pasada: se toma junto a esa comida
        # A 1 h de las comidas principales y del otro extra.
        assert all(abs(minutos(extra) - minutos(t)) >= 60 for t in principales + h.extras[:i])


def test_con_tres_sesiones_busca_otros_huecos_libres():
    """Lo encontró /code-review: solo quedaba 1 hueco y los días pesados a 90 kg fallaban."""
    h = horario(ses("pista", time(9), 180, "fuerte"), ses("gimnasio", time(15), 150, "fuerte"),
                ses("pista", time(21), 150, "fuerte"))
    assert len(h.extras) == 2
    assert h.extras[0] == time(19)          # primero, las horas de siempre que estén libres


def test_sin_ningun_hueco_el_extra_va_con_una_comida():
    h = horario(ses("pista", time(7), 360, "media"), ses("pista", time(13), 360, "media"),
                ses("pista", time(19), 360, "media"))
    assert all(e in h.horas.values() or not h.extras for e in h.extras)


def test_sin_huecos_libres_no_pone_extras_mal_colocados():
    h = colocar_horas(Dia(sesiones=DIAS_VARIADOS[-2]))
    assert time(11) not in h.extras                      # dentro del gimnasio de 10:30 a 11:30
    assert h.extras[0] == time(23, 15)                   # el primero que se coge es uno libre


# --- Búsqueda podada y caché (lo pidió /code-review por rendimiento) ---

def busqueda_completa(dia) -> dict:
    """La búsqueda de antes: todas las combinaciones. Lenta, solo para comparar."""
    from itertools import product

    from app.horario import franjas_del_dia, nota, tramos
    sesiones = tramos(Dia(sesiones=dia))
    franjas = franjas_del_dia(sesiones)
    opciones = [range(ini, fin + 1, 15) for ini, fin in franjas.values()]
    mejor = min((dict(zip(franjas, c)) for c in product(*opciones)), key=lambda h: nota(h, sesiones))
    return {m: a_hora(t) for m, t in mejor.items()}


@pytest.mark.parametrize("dia", [
    [partido(18)],
    [ses("gimnasio", time(8), 60, "media"), ses("pista", time(13), 90, "media"), partido(21)],
])
def test_la_busqueda_podada_da_lo_mismo_que_la_completa(dia):
    assert colocar_horas(Dia(sesiones=dia)).horas == busqueda_completa(dia)


def test_dia_imposible_igual_de_bueno_que_la_busqueda_completa_y_rapido():
    """Sin ninguna combinación limpia se busca de 30 en 30 min: el resultado puede cambiar de
    hora, pero no tener más fallos graves que el mejor de 15 en 15."""
    import time as reloj

    from app.horario import HABITUAL, horario_de_sesiones, nota, tramos
    dia = [ses("partido", time(8), 360, "fuerte"), ses("partido", time(14), 360, "fuerte"),
           ses("pista", time(20), 240, "media")]
    sesiones = tramos(Dia(sesiones=dia))
    inicio = reloj.perf_counter()
    h = horario_de_sesiones.__wrapped__(tuple(sesiones))   # sin caché, para medir
    assert reloj.perf_counter() - inicio < 0.3
    en_minutos = {m: int(minutos(t)) for m, t in h.horas.items()}
    completa = {m: int(minutos(t)) for m, t in busqueda_completa(dia).items()}
    assert nota(en_minutos, sesiones)[0] == nota(completa, sesiones)[0]
    assert set(en_minutos) == set(HABITUAL)


def test_la_cache_devuelve_copias():
    dia = Dia(sesiones=[partido(18)])
    primero = colocar_horas(dia)
    primero.motivos.append("cambiado desde fuera")
    primero.horas[D] = time(3)
    segundo = colocar_horas(dia)
    assert "cambiado desde fuera" not in segundo.motivos
    assert segundo.horas[D] != time(3)
