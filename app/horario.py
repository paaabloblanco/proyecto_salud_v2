"""Coloca las horas de las comidas de un día según sus sesiones. Sin IA.

Reglas con fuente (docs/investigacion_nutricion.md, apartado "Horarios"):
  - Partido: comida previa entre 3 y 4 h antes (UEFA, Collins et al. 2021, BJSM 55:416).
    Si no cabe, lo más cerca posible, pero nunca en la última hora: ACSM acepta de 1 a 4 h
    (Thomas et al. 2016).
  - Partido o sesión fuerte: comida de recuperación en las 2 h siguientes al final
    (ACSM 2016; NATA, McDermott et al. 2017).

Decisiones de diseño (decisiones.md, 2026-12-17), PENDIENTES DE VALIDAR POR UN DIETISTA-NUTRICIONISTA:
  - Cada comida principal solo se mueve dentro de su franja (FRANJAS), de 15 en 15 min.
  - Ninguna comida durante una sesión y al menos 2 h entre comidas principales.
  - Tras un partido de noche, la cena puede ir hasta las 23:45.

Cómo funciona: se prueban todas las combinaciones de horas dentro de las franjas y se queda
la que menos reglas incumple; a igualdad, la más parecida al horario habitual. Si alguna regla
no se puede cumplir, el horario sale igualmente, con un aviso que lo explica.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from datetime import time
from itertools import product
from typing import NamedTuple

from app.catalogo import Momento
from app.modelos import Dia, Intensidad, TipoSesion, minuto_del_dia

PASO_MIN = 15
PASO_DIA_IMPOSIBLE = 30   # solo si no hay ninguna combinación sin fallos graves


def minutos(h: int, m: int = 0) -> int:
    return h * 60 + m


# Horario de un día sin sesiones. Es el que se usaba antes de este módulo.
HABITUAL = {
    Momento.DESAYUNO: minutos(8, 30),
    Momento.COMIDA: minutos(14),
    Momento.MERIENDA: minutos(17, 30),
    Momento.CENA: minutos(21, 30),
}
# Entre qué horas puede ir cada comida principal (horarios españoles realistas).
FRANJAS = {
    Momento.DESAYUNO: (minutos(7, 30), minutos(10, 30)),
    Momento.COMIDA: (minutos(13), minutos(15, 30)),
    Momento.MERIENDA: (minutos(16, 30), minutos(19)),
    Momento.CENA: (minutos(20), minutos(23)),
}
FIN_CENA_TRAS_PARTIDO = minutos(23, 45)
PREVIA_IDEAL = (180, 240)      # minutos antes del partido (UEFA)
PREVIA_MINIMO = 60             # nada en la última hora (ACSM: de 1 a 4 h)
RECUPERACION_MAX = 120         # minutos tras acabar (ACSM, NATA)
SEPARACION_MIN = 120           # entre comidas principales
# Los extras (tentempiés), en orden de preferencia: a media mañana y antes de dormir.
EXTRA_TRAS_DESAYUNO = 150      # 8:30 -> 11:00
EXTRA_TRAS_CENA = 105          # 21:30 -> 23:15
MARGEN_EXTRA = 60              # un extra, al menos a 1 h de una comida principal
PRIMERA_HORA_EXTRA = minutos(7)
ULTIMA_HORA_EXTRA = minutos(23, 45)
MAX_EXTRAS = 2


def a_hora(m: float) -> time:
    m = int(m)
    return time(m // 60, m % 60)


def texto_duracion(m: float) -> str:
    """135 -> '2 h 15 min'; 120 -> '2 h'; 45 -> '45 min'."""
    h, resto = divmod(int(m), 60)
    if h and resto:
        return f"{h} h {resto} min"
    return f"{h} h" if h else f"{resto} min"


@dataclass(frozen=True)
class Horario:
    """Horas de las comidas de un día y el porqué de cada cambio (lo escribe el código)."""
    horas: dict[Momento, time]
    extras: list[time]                                  # de 0 a 2, en orden de preferencia
    motivos: list[str] = field(default_factory=list)   # reglas que se cumplen
    avisos: list[str] = field(default_factory=list)    # reglas que no se pueden cumplir


class Tramo(NamedTuple):
    inicio: float
    fin: float
    nombre: str          # "el partido de las 19:00"
    partido: bool
    recuperar: bool      # pide comida de recuperación


def tramos(dia: Dia) -> list[Tramo]:
    resultado = []
    for s in sorted(dia.sesiones, key=lambda s: s.hora):
        inicio = minuto_del_dia(s.hora)
        partido = s.tipo is TipoSesion.PARTIDO
        nombre = f"el partido de las {s.hora:%H:%M}" if partido else f"la sesión de las {s.hora:%H:%M}"
        resultado.append(Tramo(inicio, inicio + s.duracion_min, nombre, partido,
                               partido or s.nivel() is Intensidad.FUERTE))
    return resultado


class Revision(NamedTuple):
    graves: int          # comidas imposibles: durante una sesión, muy pegadas...
    desvio: float        # minutos que faltan o sobran para cumplir las reglas con fuente
    motivos: list[str]
    avisos: list[str]


def revisar(horas: dict[Momento, int], sesiones: list[Tramo], con_textos: bool = True) -> Revision:
    """Comprueba un horario. Con con_textos=False no escribe los mensajes (más rápido)."""
    graves, desvio = 0, 0.0
    motivos: list[str] = []
    avisos: list[str] = []
    orden = sorted(horas.items(), key=lambda par: par[1])

    for (m1, t1), (m2, t2) in zip(orden, orden[1:]):
        if t2 - t1 < SEPARACION_MIN:
            graves += 1
            if con_textos:
                avisos.append(f"Entre {m1} ({a_hora(t1):%H:%M}) y {m2} ({a_hora(t2):%H:%M}) "
                              f"hay menos de {texto_duracion(SEPARACION_MIN)}.")

    for s in sesiones:
        for momento, t in orden:
            if s.inicio <= t < s.fin:
                graves += 1
                if con_textos:
                    avisos.append(f"{momento.capitalize()} a las {a_hora(t):%H:%M} coincide con {s.nombre}.")

        if s.partido:
            del_partido = f"del partido de las {a_hora(s.inicio):%H:%M}"
            antes = [(m, t) for m, t in orden if t <= s.inicio - PREVIA_MINIMO]
            for momento, t in orden:
                if s.inicio - PREVIA_MINIMO < t < s.inicio:
                    graves += 1
                    if con_textos:
                        avisos.append(f"{momento.capitalize()} a las {a_hora(t):%H:%M}: menos de 1 h "
                                      f"antes {del_partido}.")
            if not antes:
                desvio += PREVIA_IDEAL[1]
                if con_textos:
                    avisos.append(f"No cabe una comida al menos 1 h antes {del_partido}.")
            else:
                # La comida previa es la más cercana a la ventana de 3-4 h.
                def fuera(par):
                    margen = s.inicio - par[1]
                    return max(PREVIA_IDEAL[0] - margen, margen - PREVIA_IDEAL[1], 0)
                momento, t = min(antes, key=fuera)
                desvio += fuera((momento, t))
                if con_textos:
                    texto = (f"{momento.capitalize()} a las {a_hora(t):%H:%M}, "
                             f"{texto_duracion(s.inicio - t)} antes {del_partido}")
                    if fuera((momento, t)) == 0:
                        motivos.append(f"{texto} (comida previa: 3-4 h antes).")
                    else:
                        avisos.append(f"{texto}: lo recomendado es comer 3-4 h antes y no cabe mejor.")

        if s.recuperar:
            despues = [(m, t) for m, t in orden if t >= s.fin]
            que = "el partido" if s.partido else "la sesión fuerte"
            if not despues:
                desvio += RECUPERACION_MAX
                if con_textos:
                    avisos.append(f"No queda ninguna comida después de {s.nombre} para recuperar.")
            else:
                momento, t = despues[0]
                retraso = t - s.fin
                desvio += max(0, retraso - RECUPERACION_MAX)
                if con_textos:
                    cuando = (f"justo al acabar {que}" if retraso == 0
                              else f"{texto_duracion(retraso)} después de acabar {que}")
                    texto = f"{momento.capitalize()} a las {a_hora(t):%H:%M}, {cuando}"
                    if retraso <= RECUPERACION_MAX:
                        motivos.append(f"{texto} (recuperación: en las 2 h siguientes).")
                    else:
                        avisos.append(f"{texto}: lo recomendado es comer en las 2 h siguientes y no cabe antes.")
    return Revision(graves, desvio, motivos, avisos)


def nota(horas: dict[Momento, int], sesiones: list[Tramo]) -> tuple[int, float, float]:
    """Más baja es mejor: primero lo imposible, luego las reglas, luego parecerse al habitual."""
    r = revisar(horas, sesiones, con_textos=False)
    parecido = sum(abs(horas[m] - HABITUAL[m]) for m in HABITUAL)
    return r.graves, r.desvio, parecido


def franjas_del_dia(sesiones: list[Tramo]) -> dict[Momento, tuple[int, int]]:
    franjas = dict(FRANJAS)
    if any(s.partido and s.fin + RECUPERACION_MAX > FRANJAS[Momento.CENA][1] for s in sesiones):
        franjas[Momento.CENA] = (FRANJAS[Momento.CENA][0], FIN_CENA_TRAS_PARTIDO)
    return franjas


def colocar_extras(horas: dict[Momento, int], sesiones: list[Tramo]) -> list[time]:
    """Hasta 2 horas para los extras, EN ORDEN DE PREFERENCIA (el montador coge las primeras
    que necesite). Nunca dentro de una sesión ni en la hora previa a un partido. Tres pasadas:
      1. Las horas de siempre (media mañana, antes de dormir...), si están libres: a 1 h de
         las comidas principales y del otro extra.
      2. Cualquier cuarto de hora libre, del más alejado de las comidas principales al menos.
      3. Si aún faltan, junto a una comida principal (se toma con ella): mejor eso que un día
         pesado sin plan (lo encontró /code-review con 3 sesiones al día a 90 kg)."""
    d, c, me, ce = (horas[m] for m in (Momento.DESAYUNO, Momento.COMIDA, Momento.MERIENDA, Momento.CENA))
    preferidas = [d + EXTRA_TRAS_DESAYUNO, ce + EXTRA_TRAS_CENA, (c + me) // 2, (me + ce) // 2, (d + c) // 2]

    def fuera_de_sesiones(t: int) -> bool:
        return not any(s.inicio - (PREVIA_MINIMO if s.partido else 0) <= t < s.fin for s in sesiones)

    def libre(t: int, elegidas: list[int]) -> bool:
        return (PRIMERA_HORA_EXTRA <= t <= ULTIMA_HORA_EXTRA and fuera_de_sesiones(t)
                and all(abs(t - h) >= MARGEN_EXTRA for h in [*horas.values(), *elegidas]))

    def lejania(t: int) -> int:
        return min(abs(t - h) for h in horas.values())

    cuartos = range(PRIMERA_HORA_EXTRA, ULTIMA_HORA_EXTRA + 1, PASO_MIN)
    pasadas = [
        [t - t % PASO_MIN for t in preferidas],
        sorted(cuartos, key=lejania, reverse=True),   # sorted es estable: a igualdad, la más temprana
    ]
    elegidas: list[int] = []
    for pasada in pasadas:
        for t in pasada:
            if len(elegidas) < MAX_EXTRAS and libre(t, elegidas):   # libre() ya descarta repetidas
                elegidas.append(t)
    for momento in (Momento.DESAYUNO, Momento.MERIENDA, Momento.COMIDA, Momento.CENA):
        t = horas[momento]
        if len(elegidas) < MAX_EXTRAS and t not in elegidas and fuera_de_sesiones(t):
            elegidas.append(t)
    return [a_hora(t) for t in elegidas]


def colocar_horas(dia: Dia) -> Horario:
    """Horario de las comidas de un día según sus sesiones, con sus motivos y avisos."""
    h = horario_de_sesiones(tuple(tramos(dia)))
    # Copia: el resultado guardado en la caché no se puede cambiar desde fuera.
    return Horario(horas=dict(h.horas), extras=list(h.extras), motivos=list(h.motivos), avisos=list(h.avisos))


def combinaciones_limpias(franjas: dict[Momento, tuple[int, int]], sesiones: list[Tramo]):
    """Las combinaciones sin nada imposible (graves = 0): ninguna comida dentro de una sesión
    ni en la última hora antes de un partido, y 2 h entre comidas principales. Descarta pronto:
    si el desayuno ya choca, no prueba ninguna de sus combinaciones. Mismo orden que product(),
    así que en un empate gana la misma que con la búsqueda completa."""
    def limpia(t: int) -> bool:
        return not any(s.inicio <= t < s.fin or (s.partido and s.inicio - PREVIA_MINIMO < t < s.inicio)
                       for s in sesiones)

    opciones = [[t for t in range(ini, fin + 1, PASO_MIN) if limpia(t)] for ini, fin in franjas.values()]

    def seguir(elegidas: list[int], i: int):
        if i == len(opciones):
            yield dict(zip(franjas, elegidas))
            return
        for t in opciones[i]:
            if not elegidas or t - elegidas[-1] >= SEPARACION_MIN:
                yield from seguir(elegidas + [t], i + 1)

    yield from seguir([], 0)


@lru_cache(maxsize=1024)   # acotada: las sesiones llegan del navegador y podrían ser infinitas
def horario_de_sesiones(sesiones: tuple[Tramo, ...]) -> Horario:
    """Busca el mejor horario. Si hay alguno sin nada imposible, el mejor está entre las
    combinaciones limpias (rápido); si no, se prueban todas de 30 en 30 min (días imposibles)."""
    sesiones = list(sesiones)
    mejor = HABITUAL
    if nota(HABITUAL, sesiones) != (0, 0, 0):
        franjas = franjas_del_dia(sesiones)
        candidatas = list(combinaciones_limpias(franjas, sesiones))
        if not candidatas:
            # Día imposible: se prueban todas, pero de 30 en 30 min (unas 2.000 en vez de
            # 25.000). La hora exacta importa menos cuando algo no se puede cumplir.
            opciones = [range(ini, fin + 1, PASO_DIA_IMPOSIBLE) for ini, fin in franjas.values()]
            candidatas = (dict(zip(franjas, combo)) for combo in product(*opciones))
        mejor = min(candidatas, key=lambda horas: nota(horas, sesiones))
    revision = revisar(mejor, sesiones)
    # Toda comida que cambia de hora lleva su porqué. Si ninguna regla la nombra, es que se
    # ha movido para no chocar con una sesión o con otra comida.
    explicadas = " ".join(revision.motivos + revision.avisos)
    movidas = [
        f"{m.capitalize()} a las {a_hora(t):%H:%M} (normalmente a las {a_hora(HABITUAL[m]):%H:%M}) "
        "para encajar con las sesiones del día."
        for m, t in mejor.items()
        if t != HABITUAL[m] and f"{m.capitalize()} a las {a_hora(t):%H:%M}" not in explicadas
    ]
    return Horario(
        horas={m: a_hora(t) for m, t in mejor.items()},
        extras=colocar_extras(mejor, sesiones),
        motivos=revision.motivos + movidas,
        avisos=revision.avisos,
    )


HORARIO_HABITUAL = colocar_horas(Dia())
