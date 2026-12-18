"""Monta un día de comidas: ajusta las raciones de unos platos para cumplir el objetivo.

Cómo funciona (sin IA):
  1. Los ingredientes se juntan en tres bloques que se pueden subir o bajar: hidratos (arroz,
     pan, patata...), proteína y grasa. Verdura, fruta, lácteos y dulce no se tocan.
  2. Se prueban todas las combinaciones de tamaños de FACTORES (0,5 = media ración,
     1 = ración del catálogo, 1,4 = ración grande).
  3. Se queda la que mejor cumple el objetivo cambiando menos los platos.
  4. Si no hay ninguna, o los hidratos rozan el mínimo, se prueba con un extra, y después dos.
  5. El resultado pasa por problemas_dia(), la misma verificación de siempre.

montar_semana() elige qué platos van cada día, sin repetir plato dos días seguidos
si hay alternativa, y monta cada día con montar_dia(). Las horas de cada comida las pone
app/horario.py según las sesiones del día; sin horario, se usa el habitual.

Los límites de ración son una propuesta propia, PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA.
"""

from collections import Counter
from collections.abc import Iterable
from itertools import combinations, product

from app.catalogo import Catalogo, Grupo, Momento, Plato
from app.horario import HORARIO_HABITUAL, Horario
from app.plan import CERO, DiaPlan, Macros, PlanSemana
from app.reglas import ObjetivoDiaGramos, Rango
from app.sustitucion import platos_sin_rechazados
from app.verificacion import NOMBRES_DIAS, problemas_dia

# Tamaños de ración que se prueban: de 0,5 a 1,4 veces la del catálogo, de 0,1 en 0,1.
# Con 1,6 cabían más hidratos sin extras, pero salían platos de 480 g de arroz.
FACTORES = [n / 10 for n in range(5, 15)]
GRUPOS_AJUSTABLES = (Grupo.HIDRATOS, Grupo.PROTEINA, Grupo.GRASA)
MAX_EXTRAS = 2
# Las raciones y los mínimos del catálogo están pensados para este peso.
PESO_REFERENCIA_KG = 70
# Los hidratos se consideran justos si están en el 10 % de abajo del rango.
MARGEN_HIDRATOS = 0.1

# Las comidas principales del día y su hora habitual (sin sesiones).
HORAS = HORARIO_HABITUAL.horas


class DiaImposible(Exception):
    """Con estos platos no se llega al objetivo sin raciones exageradas."""


def redondear(cantidad_g: float, grupo: Grupo) -> int:
    """Cantidades que se pueden pesar: de 5 en 5 g, y la grasa (aceite, nueces) de 1 en 1."""
    paso = 1 if grupo is Grupo.GRASA else 5
    return max(paso, round(cantidad_g / paso) * paso)


def escalar(plato: Plato, factores: dict[Grupo, float], grupos: dict[str, Grupo]) -> Plato:
    """Copia del plato con las raciones cambiadas. El plato del catálogo no se modifica."""
    ingredientes = []
    for ingrediente in plato.ingredientes:
        grupo = grupos[ingrediente.alimento]
        if grupo in factores:
            cantidad = redondear(max(ingrediente.cantidad_g * factores[grupo], ingrediente.minimo_g), grupo)
            ingrediente = ingrediente.model_copy(update={"cantidad_g": cantidad})
        ingredientes.append(ingrediente)
    return plato.model_copy(update={"ingredientes": ingredientes})


def adaptar_al_peso(plato: Plato, peso_kg: float, grupos: dict[str, Grupo]) -> Plato:
    """Reduce las raciones ajustables y sus mínimos para quien pesa menos de 70 kg: 100 g de
    pollo no son lo mismo para 50 kg. Por encima no se agranda el plato: para eso están los extras."""
    proporcion = min(1, peso_kg / PESO_REFERENCIA_KG)
    ingredientes = [
        i.model_copy(update={"cantidad_g": i.cantidad_g * proporcion, "minimo_g": i.minimo_g * proporcion})
        if grupos[i.alimento] in GRUPOS_AJUSTABLES else i
        for i in plato.ingredientes
    ]
    return plato.model_copy(update={"ingredientes": ingredientes})


def distancia(valor: float, rango: Rango) -> float:
    """0 en el centro del rango, 1 en el borde y más de 1 fuera."""
    mitad = (rango.maximo - rango.minimo) / 2
    if mitad == 0:
        return 0.0 if valor == rango.centro() else float("inf")
    return abs(valor - rango.centro()) / mitad


def justo_de_hidratos(dia: DiaPlan, objetivo: ObjetivoDiaGramos) -> bool:
    """True si los hidratos cumplen rozando el mínimo: ahí conviene añadir un extra."""
    rango = objetivo.rango_hidratos_g
    return dia.totales().hidratos_g < rango.minimo + MARGEN_HIDRATOS * (rango.maximo - rango.minimo)


def macros_del_grupo(catalogo: Catalogo, platos: list[Plato], grupo: Grupo | None) -> Macros:
    """Suma de los ingredientes de un grupo. Con None, los de los grupos que no se ajustan."""
    alimentos = {a.id: a for a in catalogo.alimentos}
    total = CERO
    for plato in platos:
        for ingrediente in plato.ingredientes:
            alimento = alimentos[ingrediente.alimento]
            if (alimento.grupo if alimento.grupo in GRUPOS_AJUSTABLES else None) == grupo:
                total += alimento.racion(ingrediente.cantidad_g).macros()
    return total


def mejor_ajuste(catalogo: Catalogo, platos: list[Plato], objetivo: ObjetivoDiaGramos) -> tuple[float, list[Plato]] | None:
    """(nota, platos con las raciones ajustadas) de la mejor combinación, o None si ninguna
    cumple. Una nota más baja es mejor."""
    grupos = {a.id: a.grupo for a in catalogo.alimentos}
    fijo = macros_del_grupo(catalogo, platos, None)
    # Cada bloque en cada tamaño, ya redondeado y con sus mínimos: 30 cálculos en vez de 1.000.
    tabla = {
        (g, f): macros_del_grupo(catalogo, [escalar(p, {g: f}, grupos) for p in platos], g)
        for g in GRUPOS_AJUSTABLES for f in FACTORES
    }
    mejor = None
    for factores in product(FACTORES, repeat=len(GRUPOS_AJUSTABLES)):
        bloques = [fijo] + [tabla[g, f] for g, f in zip(GRUPOS_AJUSTABLES, factores)]
        # model_construct no valida: son sumas nuestras y validar 1.000 veces es lento.
        total = Macros.model_construct(
            hidratos_g=sum(b.hidratos_g for b in bloques),
            proteina_g=sum(b.proteina_g for b in bloques),
            grasa_g=sum(b.grasa_g for b in bloques),
        )
        distancias = [
            distancia(total.hidratos_g, objetivo.rango_hidratos_g),
            distancia(total.proteina_g, objetivo.rango_proteina_g),
            distancia(total.porcentaje_grasa(), objetivo.porcentaje_grasa),
        ]
        if max(distancias) > 1:
            continue
        # Al cuadrado: mejor tres cambios pequeños que uno grande.
        nota = sum(d ** 2 for d in distancias) + sum((f - 1) ** 2 for f in factores)
        if mejor is None or nota < mejor[0]:
            mejor = (nota, factores)
    if mejor is None:
        return None
    nota, factores = mejor
    return nota, [escalar(p, dict(zip(GRUPOS_AJUSTABLES, factores)), grupos) for p in platos]


def montar_dia(
    catalogo: Catalogo,
    platos: list[Plato],
    objetivo: ObjetivoDiaGramos,
    peso_kg: float,
    extras: list[Plato] | None = None,
    horario: Horario = HORARIO_HABITUAL,
) -> DiaPlan:
    """Día con esos platos y raciones ajustadas, ya verificado. Solo pone extras si sin ellos
    no se cumple o los hidratos quedan justos. Lanza DiaImposible si no se puede."""
    grupos = {a.id: a.grupo for a in catalogo.alimentos}
    platos = [adaptar_al_peso(p, peso_kg, grupos) for p in platos]
    extras = [adaptar_al_peso(p, peso_kg, grupos) for p in extras or []]
    reserva = None   # el mejor día que cumple, aunque vaya justo de hidratos
    # Tantos extras como huecos libres tenga el horario: si no, zip() perdería platos sin avisar.
    for cuantos in range(min(MAX_EXTRAS, len(horario.extras)) + 1):
        opciones = []
        for elegidos in combinations(extras, cuantos):
            ajuste = mejor_ajuste(catalogo, platos + list(elegidos), objetivo)
            if ajuste is not None:
                opciones.append(ajuste)
        if not opciones:
            continue
        _, ajustados = min(opciones, key=lambda opcion: opcion[0])
        horas = [horario.horas[p.momento] for p in platos] + horario.extras[:cuantos]
        comidas = [catalogo.servir(p, hora) for p, hora in zip(ajustados, horas, strict=True)]
        dia = DiaPlan(comidas=sorted(comidas, key=lambda c: c.hora))
        if problemas_dia(dia, objetivo, "día"):
            continue   # red de seguridad: nunca sale un día sin verificar
        if not justo_de_hidratos(dia, objetivo):
            return dia
        if reserva is None or dia.totales().hidratos_g > reserva.totales().hidratos_g:
            reserva = dia
    if reserva is not None:
        return reserva
    raise DiaImposible("Con estos platos no se llega al objetivo del día.")


def combinaciones_ordenadas(
    por_momento: list[list[Plato]], ayer: set[str], usos: Counter
) -> list[tuple[Plato, ...]]:
    """Todas las formas de elegir un plato para cada momento del día, de la más variada a la
    menos: primero las que repiten menos platos de ayer y, a igualdad, las que usan platos
    menos vistos esta semana. sorted() mantiene el orden del catálogo en los empates, así
    que el resultado es siempre el mismo."""
    return sorted(
        product(*por_momento),
        key=lambda combo: (
            sum(p.id in ayer for p in combo),
            sum(usos[p.id] for p in combo),
        ),
    )


def montar_semana(
    catalogo: Catalogo,
    objetivos: list[ObjetivoDiaGramos],
    peso_kg: float,
    rechazados: Iterable[str] = (),
    horarios: list[Horario] | None = None,
) -> PlanSemana:
    """Plan de 7 días (0 = lunes), cada uno verificado contra su objetivo. horarios trae las
    horas de cada día (app/horario.py, colocar_horas); sin ellos, todos con el habitual.

    Cada día prueba las combinaciones de platos en orden (combinaciones_ordenadas) y se queda
    con la primera que cumple. Si solo queda un plato para un momento, se repite: mejor
    repetir que no dar plan. Lanza DiaImposible, con el nombre del día, si no hay solución.
    """
    # Los platos con un alimento rechazado se adaptan con su sustituto (app/sustitucion.py);
    # si no tiene, el plato no se usa.
    disponibles = platos_sin_rechazados(catalogo, set(rechazados))
    por_momento = [[p for p in disponibles if p.momento is m] for m in HORAS]
    extras = [p for p in disponibles if p.momento is Momento.EXTRA]
    if not all(por_momento):
        raise DiaImposible("Sin esos alimentos no quedan platos para alguna comida del día.")

    dias = []
    ayer: set[str] = set()
    usos: Counter = Counter()
    if horarios is None:
        horarios = [HORARIO_HABITUAL] * len(NOMBRES_DIAS)
    # strict=True: si no llegan 7 objetivos u horarios es un error de programación y debe saltar.
    for nombre, objetivo, horario in zip(NOMBRES_DIAS, objetivos, horarios, strict=True):
        for combo in combinaciones_ordenadas(por_momento, ayer, usos):
            try:
                dia = montar_dia(catalogo, list(combo), objetivo, peso_kg, extras, horario)
            except DiaImposible:
                continue   # esta combinación no llega: se prueba la siguiente
            break
        else:   # el for terminó sin break: ninguna combinación cumple
            raise DiaImposible(f"El {nombre} no se llega al objetivo con los platos disponibles.")
        dias.append(dia)
        ayer = {p.id for p in combo}
        usos.update(ayer)
    return PlanSemana(dias=dias)
