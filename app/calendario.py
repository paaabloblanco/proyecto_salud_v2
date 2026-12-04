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


# Más de 2 h de sesiones en un día = carga muy alta.
# Propuesta propia, PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA (dossier, V22-V25).
MINUTOS_CARGA_MUY_ALTA = 120


def hay_partido(dia: Dia) -> bool:
    """True si alguna sesión del día es un partido."""
    return any(sesion.tipo is TipoSesion.PARTIDO for sesion in dia.sesiones)


def carga_del_dia(dia: Dia) -> TipoDia:
    """Carga de un día SIN partido, según sus sesiones.

    Regla de combinación (dossier, V22-V25, pendiente del dietista):
      - 0 sesiones                                    -> descanso
      - 2 o más sesiones con alguna fuerte, o > 2 h   -> muy alta
      - alguna fuerte                                 -> alta
      - alguna media (y ninguna fuerte)               -> media
      - solo suaves                                   -> baja
    """
    if not dia.sesiones:
        return TipoDia.DESCANSO

    niveles = [sesion.nivel() for sesion in dia.sesiones]
    minutos_totales = sum(sesion.duracion_min for sesion in dia.sesiones)
    alguna_fuerte = Intensidad.FUERTE in niveles

    if (len(dia.sesiones) >= 2 and alguna_fuerte) or minutos_totales > MINUTOS_CARGA_MUY_ALTA:
        return TipoDia.CARGA_MUY_ALTA
    if alguna_fuerte:
        return TipoDia.CARGA_ALTA
    if Intensidad.MEDIA in niveles:
        return TipoDia.CARGA_MEDIA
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
