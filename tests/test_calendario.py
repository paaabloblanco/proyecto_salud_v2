import pytest

from app.calendario import TipoDia, carga_del_dia, clasificar_semana, hay_partido
from app.modelos import Dia, Semana
from tests.ayudas import sesion


# Días de ejemplo para que las semanas de los tests se lean de un vistazo.
P = {"sesiones": [sesion("partido", intensidad="fuerte")]}   # partido
A = {"sesiones": [sesion(intensidad="fuerte")]}              # carga alta
M = {"sesiones": [sesion(intensidad="media")]}               # carga media
B = {"sesiones": [sesion(intensidad="suave")]}               # carga baja
D = {"sesiones": []}                              # descanso


def crear_semana(dias: list[dict]) -> Semana:
    return Semana(dias=dias, peso_kg=70)


def dia(*sesiones: dict) -> Dia:
    """Crea un Dia con esas sesiones, separadas 4 h para que no se solapen (09:00, 13:00, 17:00)."""
    con_hora = [s | {"hora": f"{9 + 4 * i:02d}:00"} for i, s in enumerate(sesiones)]
    return Dia(sesiones=con_hora)


# --- hay_partido ----------------------------------------------------------

def test_hay_partido_con_un_partido():
    assert hay_partido(dia(sesion("partido")))


def test_hay_partido_aunque_no_sea_la_primera_sesion():
    assert hay_partido(dia(sesion("gimnasio"), sesion("partido")))


def test_no_hay_partido_en_descanso_ni_en_entreno():
    assert not hay_partido(dia())
    assert not hay_partido(dia(sesion("pista"), sesion("gimnasio")))


# --- carga_del_dia --------------------------------------------------------

def test_sin_sesiones_es_descanso():
    assert carga_del_dia(dia()) is TipoDia.DESCANSO


@pytest.mark.parametrize(
    "intensidad, esperado",
    [("suave", TipoDia.CARGA_BAJA), ("media", TipoDia.CARGA_MEDIA), ("fuerte", TipoDia.CARGA_ALTA)],
)
def test_una_sesion_da_la_carga_de_su_intensidad(intensidad, esperado):
    assert carga_del_dia(dia(sesion(intensidad=intensidad))) is esperado


def test_la_sesion_mas_dura_manda():
    assert carga_del_dia(dia(sesion(intensidad="suave"), sesion(intensidad="media", duracion=30))) \
        is TipoDia.CARGA_MEDIA


def test_dos_suaves_cortas_son_carga_baja():
    assert carga_del_dia(dia(sesion(intensidad="suave", duracion=45),
                             sesion(intensidad="suave", duracion=45))) is TipoDia.CARGA_BAJA


def test_doble_sesion_corta_con_una_fuerte_es_alta_no_muy_alta():
    """Regla por horas: 30 + 60 = 90 min. Ser doble sesión ya no basta para muy alta."""
    dia_doble = dia(sesion("gimnasio", duracion=30, intensidad="suave"),
                    sesion("pista", duracion=60, intensidad="fuerte"))
    assert carga_del_dia(dia_doble) is TipoDia.CARGA_ALTA


def test_doble_sesion_larga_con_una_fuerte_es_muy_alta():
    """El caso real: 60 min de gimnasio + 90 de pista fuerte = 150 min."""
    dia_doble = dia(sesion("gimnasio", duracion=60, intensidad="media"),
                    sesion("pista", duracion=90, intensidad="fuerte"))
    assert carga_del_dia(dia_doble) is TipoDia.CARGA_MUY_ALTA


@pytest.mark.parametrize(
    "intensidad, hasta_2_horas, mas_de_2_horas",
    [
        ("suave", TipoDia.CARGA_BAJA, TipoDia.CARGA_BAJA),
        ("media", TipoDia.CARGA_MEDIA, TipoDia.CARGA_ALTA),
        ("fuerte", TipoDia.CARGA_ALTA, TipoDia.CARGA_MUY_ALTA),
    ],
)
def test_el_limite_de_2_horas(intensidad, hasta_2_horas, mas_de_2_horas):
    """120 min justos no pasan de 2 h; 121 sí. Cada fila de la tabla del docstring."""
    assert carga_del_dia(dia(sesion(intensidad=intensidad, duracion=120))) is hasta_2_horas
    assert carga_del_dia(dia(sesion(intensidad=intensidad, duracion=121))) is mas_de_2_horas


def test_solo_suaves_es_baja_aunque_sean_muchas_horas():
    """ACSM: 'ligera' es por intensidad (técnica, recuperación), no por duración."""
    tres_suaves = dia(sesion(intensidad="suave", duracion=90), sesion(intensidad="suave", duracion=90),
                      sesion(intensidad="suave", duracion=90))
    assert carga_del_dia(tres_suaves) is TipoDia.CARGA_BAJA


def test_las_suaves_suman_minutos_si_hay_algo_mas_duro():
    """45 min fuertes + 90 suaves = 135 min: pasa de 2 h aunque lo fuerte sea corto."""
    dia_mixto = dia(sesion(intensidad="fuerte", duracion=45), sesion(intensidad="suave", duracion=90))
    assert carga_del_dia(dia_mixto) is TipoDia.CARGA_MUY_ALTA


def test_doble_media_de_justo_2_horas_es_media():
    dia_doble = dia(sesion(intensidad="media", duracion=60), sesion(intensidad="media", duracion=60))
    assert carga_del_dia(dia_doble) is TipoDia.CARGA_MEDIA


def test_el_rpe_cuenta_como_su_nivel():
    con_rpe = sesion(duracion=60, intensidad=None, rpe=8)   # 8 -> fuerte
    assert carga_del_dia(dia(con_rpe)) is TipoDia.CARGA_ALTA


# --- clasificar_semana ----------------------------------------------------

def test_semana_sin_partidos_cada_dia_es_su_carga():
    #                         L  M  X  J  V  S  D
    semana = crear_semana([A, D, B, M, D, B, D])
    assert clasificar_semana(semana) == [
        TipoDia.CARGA_ALTA,
        TipoDia.DESCANSO,
        TipoDia.CARGA_BAJA,
        TipoDia.CARGA_MEDIA,
        TipoDia.DESCANSO,
        TipoDia.CARGA_BAJA,
        TipoDia.DESCANSO,
    ]


def test_descanso_antes_de_partido_es_dia_antes():
    #                         L  M  X  J  V  S  D
    semana = crear_semana([A, D, P, A, D, B, D])
    assert clasificar_semana(semana)[1] is TipoDia.DIA_ANTES_PARTIDO


def test_entreno_antes_de_partido_es_dia_antes():
    """Decisión: el día antes de partido manda sobre la carga del día."""
    #                         L  M  X  J  V  S  D
    semana = crear_semana([A, D, B, D, A, P, D])
    assert clasificar_semana(semana)[4] is TipoDia.DIA_ANTES_PARTIDO


def test_partido_con_gimnasio_el_mismo_dia_es_partido():
    con_gimnasio = {"sesiones": [sesion("gimnasio", "10:00", 45, intensidad="suave"),
                                 sesion("partido", "20:00", 90, intensidad="fuerte")]}
    semana = crear_semana([D, D, D, D, D, con_gimnasio, D])
    assert clasificar_semana(semana)[5] is TipoDia.PARTIDO


def test_dos_partidos_seguidos_son_dos_dias_de_partido():
    """Decisión: el partido manda sobre el día antes de partido."""
    #                         L  M  X  J  V  S  D
    semana = crear_semana([A, D, B, D, D, P, P])
    assert clasificar_semana(semana)[4:] == [
        TipoDia.DIA_ANTES_PARTIDO,
        TipoDia.PARTIDO,
        TipoDia.PARTIDO,
    ]


def test_partido_el_lunes_hace_del_domingo_dia_antes():
    """Decisión: después del domingo viene el lunes de la misma semana."""
    #                         L  M  X  J  V  S  D
    semana = crear_semana([P, D, A, D, B, D, D])
    assert clasificar_semana(semana)[6] is TipoDia.DIA_ANTES_PARTIDO


def test_partido_el_domingo_no_afecta_al_lunes():
    """El lunes es el día SIGUIENTE al domingo, no el anterior: no cambia."""
    #                         L  M  X  J  V  S  D
    semana = crear_semana([A, D, B, D, A, D, P])
    assert clasificar_semana(semana) == [
        TipoDia.CARGA_ALTA,
        TipoDia.DESCANSO,
        TipoDia.CARGA_BAJA,
        TipoDia.DESCANSO,
        TipoDia.CARGA_ALTA,
        TipoDia.DIA_ANTES_PARTIDO,
        TipoDia.PARTIDO,
    ]
