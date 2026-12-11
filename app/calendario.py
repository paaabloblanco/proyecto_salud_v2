from enum import StrEnum

from app.modelos import Dia, Intensidad, Semana, TipoSesion


class TipoDia(StrEnum):
    PARTIDO = "partido"
    DIA_ANTES_PARTIDO = "dia_antes_partido"
    CARGA_MUY_ALTA = "carga_muy_alta"
    CARGA_ALTA = "carga_alta"
    CARGA_MEDIA = "carga_media"
    CARGA_BAJA = "carga_baja"
    DESCANSO = "descanso"


# Más de 2 h de sesiones en un día sube la carga un escalón (si hay algo medio o fuerte).
# Corte tomado de las horas de las guías (SEÑ 2025: "1-2 h" frente a "2-3 h").
# PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA (dossier, V22-V25).
MINUTOS_CARGA_MUY_ALTA = 120


def hay_partido(dia: Dia) -> bool:
    """True si alguna sesión del día es un partido."""
    return any(sesion.tipo is TipoSesion.PARTIDO for sesion in dia.sesiones)


def carga_del_dia(dia: Dia) -> TipoDia:
    """Carga de un día SIN partido, según la sesión más dura y los minutos totales.

    Las guías expresan los hidratos por horas de entreno al día (SEÑ 2025: 1-2 h moderadas
    -> 5-7 g/kg, 2-3 h intensas -> 7-10 g/kg; ACSM 2016: "ligera" = baja intensidad o técnica,
    sin importar la duración). Por eso (decisiones.md, 2026-12-11; dossier V22-V25,
    PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA):

                      | hasta 2 h | más de 2 h
      solo suaves     | baja      | baja
      alguna media    | media     | alta
      alguna fuerte   | alta      | muy alta

    Los minutos son los de TODAS las sesiones del día (también las suaves).
    """
    if not dia.sesiones:
        return TipoDia.DESCANSO

    niveles = [sesion.nivel() for sesion in dia.sesiones]
    minutos_totales = sum(sesion.duracion_min for sesion in dia.sesiones)
    mas_de_2_horas = minutos_totales > MINUTOS_CARGA_MUY_ALTA

    if Intensidad.FUERTE in niveles:
        return TipoDia.CARGA_MUY_ALTA if mas_de_2_horas else TipoDia.CARGA_ALTA
    if Intensidad.MEDIA in niveles:
        return TipoDia.CARGA_ALTA if mas_de_2_horas else TipoDia.CARGA_MEDIA
    return TipoDia.CARGA_BAJA


def clasificar_semana(semana: Semana) -> list[TipoDia]:
    """Tipo de cada día (0 = lunes). Prioridad: partido > día antes de partido > carga."""
    dias = semana.dias
    resultado: list[TipoDia] = []

    for i, dia in enumerate(dias):
        manana_hay_partido = hay_partido(dias[(i + 1) % 7])

        if hay_partido(dia):
            resultado.append(TipoDia.PARTIDO)
        elif manana_hay_partido:
            resultado.append(TipoDia.DIA_ANTES_PARTIDO)
        else:
            resultado.append(carga_del_dia(dia))

    return resultado
