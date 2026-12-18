"""Tests de app/montador.py: el ajuste de raciones de un día."""

import pytest

from app.calendario import TipoDia
from app.catalogo import Grupo, Momento, cargar_catalogo
from app import montador
from app.montador import (
    FACTORES, HORAS, DiaImposible, adaptar_al_peso, combinaciones_ordenadas, distancia, escalar,
    justo_de_hidratos, montar_dia, montar_semana, redondear,
)
from app.reglas import REGLAS_POR_DIA, Rango
from collections import Counter
from datetime import time

from app.horario import HORARIO_HABITUAL, Horario, colocar_horas
from app.modelos import Dia, Sesion
from tests.ayudas import sesion

from app.sustitucion import platos_sin_rechazados
from app.verificacion import problemas_dia, problemas_plan

CATALOGO = cargar_catalogo()
GRUPOS = {a.id: a.grupo for a in CATALOGO.alimentos}
PLATOS = {p.id: p for p in CATALOGO.platos}
DIA = [PLATOS[i] for i in ("tostadas_jamon", "arroz_pollo", "yogur_cereales", "merluza_patatas")]
EXTRAS = [p for p in CATALOGO.platos if p.momento is Momento.EXTRA]


def objetivo(tipo: TipoDia, peso_kg: float = 70):
    return REGLAS_POR_DIA[tipo].calcular_gramos(peso_kg, tipo)


# --- Piezas pequeñas ---

@pytest.mark.parametrize("cantidad, grupo, esperado", [
    (152.4, Grupo.HIDRATOS, 150),
    (153, Grupo.PROTEINA, 155),
    (12.6, Grupo.GRASA, 13),
    (0.2, Grupo.GRASA, 1),       # nunca 0: el ingrediente no desaparece
    (1, Grupo.HIDRATOS, 5),
])
def test_redondear(cantidad, grupo, esperado):
    assert redondear(cantidad, grupo) == esperado


@pytest.mark.parametrize("valor, esperado", [(300, 0), (200, 1), (400, 1), (450, 1.5)])
def test_distancia_al_centro(valor, esperado):
    assert distancia(valor, Rango(minimo=200, maximo=400)) == pytest.approx(esperado)


def test_distancia_con_un_rango_de_un_solo_valor_no_divide_entre_0():
    rango = Rango(minimo=6, maximo=6)
    assert distancia(6, rango) == 0
    assert distancia(7, rango) == float("inf")


def test_escalar_solo_toca_su_grupo_y_no_cambia_el_catalogo():
    original = PLATOS["arroz_pollo"]
    antes = original.model_copy(deep=True)
    nuevo = {i.alimento: i.cantidad_g for i in escalar(original, {Grupo.HIDRATOS: 0.5}, GRUPOS).ingredientes}
    assert nuevo["arroz_cocido"] == 150
    assert nuevo["pollo_plancha"] == 150 and nuevo["manzana"] == 180
    assert original == antes


def test_escalar_no_baja_del_minimo_del_plato():
    nuevo = {i.alimento: i.cantidad_g for i in escalar(PLATOS["arroz_pollo"], {Grupo.PROTEINA: 0.5}, GRUPOS).ingredientes}
    assert nuevo["pollo_plancha"] == 100


@pytest.mark.parametrize("peso_kg, pollo", [(35, 75), (70, 150), (100, 150)])
def test_adaptar_al_peso_reduce_pero_no_agranda(peso_kg, pollo):
    plato = adaptar_al_peso(PLATOS["arroz_pollo"], peso_kg, GRUPOS)
    cantidades = {i.alimento: i for i in plato.ingredientes}
    assert cantidades["pollo_plancha"].cantidad_g == pytest.approx(pollo)
    assert cantidades["pollo_plancha"].minimo_g == pytest.approx(pollo / 150 * 100)
    assert cantidades["manzana"].cantidad_g == 180   # la fruta no se ajusta


# --- montar_dia ---

@pytest.mark.parametrize("tipo", list(TipoDia))
@pytest.mark.parametrize("peso_kg", [50, 60, 75, 90])
def test_cumple_el_objetivo_en_todos_los_tipos_de_dia(tipo, peso_kg):
    meta = objetivo(tipo, peso_kg)
    dia = montar_dia(CATALOGO, DIA, meta, peso_kg, EXTRAS)
    assert problemas_dia(dia, meta, "día") == []


def test_las_raciones_no_pasan_de_los_limites():
    dia = montar_dia(CATALOGO, DIA, objetivo(TipoDia.CARGA_MUY_ALTA, 90), 90, EXTRAS)
    arroz = next(a for c in dia.comidas for a in c.alimentos if a.nombre == "Arroz blanco cocido")
    assert arroz.cantidad_g <= 300 * max(FACTORES)


def test_sin_necesidad_no_pone_extras():
    assert len(montar_dia(CATALOGO, DIA, objetivo(TipoDia.CARGA_MEDIA), 70, EXTRAS).comidas) == 4


def test_pone_extras_distintos_cuando_hacen_falta_y_en_orden_de_hora():
    dia = montar_dia(CATALOGO, DIA, objetivo(TipoDia.CARGA_MUY_ALTA, 90), 90, EXTRAS)
    nombres = [c.nombre for c in dia.comidas]
    assert len(nombres) > 4 and len(set(nombres)) == len(nombres)
    assert [c.hora for c in dia.comidas] == sorted(c.hora for c in dia.comidas)


def test_no_se_queda_rozando_el_minimo_de_hidratos_si_un_extra_lo_arregla():
    meta = objetivo(TipoDia.CARGA_MUY_ALTA, 70)   # 490-700 g
    dia = montar_dia(CATALOGO, DIA, meta, 70, EXTRAS)
    assert not justo_de_hidratos(dia, meta)
    assert dia.totales().hidratos_g >= 511


def test_sin_extras_disponibles_acepta_un_dia_justo():
    """Mejor un día que cumple por poco que ninguno."""
    platos = [PLATOS[i] for i in ("tostadas_jamon", "arroz_pollo", "bocadillo_pavo", "merluza_patatas")]
    meta = objetivo(TipoDia.CARGA_MUY_ALTA, 70)
    dia = montar_dia(CATALOGO, platos, meta, 70, extras=[])
    assert justo_de_hidratos(dia, meta) and problemas_dia(dia, meta, "día") == []


def test_si_no_se_puede_da_error_y_no_un_plan_que_no_cumple():
    with pytest.raises(DiaImposible):
        montar_dia(CATALOGO, DIA, objetivo(TipoDia.CARGA_MUY_ALTA, 200), 200, EXTRAS)


# --- Alimentos rechazados ---

def test_rechazar_avena_quita_sus_platos_y_deja_para_todo_el_dia():
    quedan = CATALOGO.sin_rechazados({"avena"})
    assert not any(i.alimento == "avena" for p in quedan for i in p.ingredientes)
    assert set(HORAS) <= {p.momento for p in quedan}
    assert len(quedan) == len(CATALOGO.platos) - 2


def test_sin_rechazados_estan_todos():
    assert CATALOGO.sin_rechazados(set()) == CATALOGO.platos


# --- montar_semana ---

# Una semana típica: partido el sábado y descanso el domingo.
SEMANA = [TipoDia.CARGA_MEDIA, TipoDia.CARGA_ALTA, TipoDia.CARGA_MUY_ALTA, TipoDia.CARGA_ALTA,
          TipoDia.DIA_ANTES_PARTIDO, TipoDia.PARTIDO, TipoDia.DESCANSO]
NOMBRES_PLATOS = {p.nombre for p in CATALOGO.platos if p.momento is not Momento.EXTRA}


def objetivos_semana(peso_kg: float = 70):
    return [objetivo(tipo, peso_kg) for tipo in SEMANA]


def platos_del_dia(dia) -> set[str]:
    """Nombres de los platos principales de un día (sin los extras)."""
    return {c.nombre for c in dia.comidas} & NOMBRES_PLATOS


@pytest.mark.parametrize("peso_kg", [50, 70, 90])
def test_la_semana_cumple_todos_los_objetivos(peso_kg):
    metas = objetivos_semana(peso_kg)
    plan = montar_semana(CATALOGO, metas, peso_kg)
    assert len(plan.dias) == 7
    assert problemas_plan(plan, metas) == []


@pytest.mark.parametrize("rechazados", [(), ("avena",)])
def test_no_repite_plato_dos_dias_seguidos_si_hay_alternativa(rechazados):
    plan = montar_semana(CATALOGO, objetivos_semana(), 70, rechazados)
    for ayer, hoy in zip(plan.dias, plan.dias[1:]):
        assert platos_del_dia(ayer) & platos_del_dia(hoy) == set()


def test_cada_dia_tiene_un_plato_de_cada_momento():
    plan = montar_semana(CATALOGO, objetivos_semana(), 70)
    for dia in plan.dias:
        assert len(platos_del_dia(dia)) == len(HORAS)


def test_reparte_los_platos_a_lo_largo_de_la_semana():
    plan = montar_semana(CATALOGO, objetivos_semana(), 70)
    usados = set().union(*(platos_del_dia(d) for d in plan.dias))
    assert usados == NOMBRES_PLATOS   # con 7 días caben los 10 platos


def test_respeta_los_rechazados():
    plan = montar_semana(CATALOGO, objetivos_semana(), 70, ["avena", "atun_lata"])
    nombres = {a.nombre for d in plan.dias for c in d.comidas for a in c.alimentos}
    assert "Copos de avena" not in nombres
    assert not any("Atún" in n for n in nombres)


def test_si_solo_queda_un_plato_lo_repite_en_vez_de_fallar():
    # Sin tomate triturado (no tiene sustituto) solo queda una comida: arroz con pollo.
    comidas = [p for p in platos_sin_rechazados(CATALOGO, {"tomate_triturado"}) if p.momento is Momento.COMIDA]
    assert [p.id for p in comidas] == ["arroz_pollo"]
    plan = montar_semana(CATALOGO, objetivos_semana(), 70, ["tomate_triturado"])
    assert all(PLATOS["arroz_pollo"].nombre in platos_del_dia(d) for d in plan.dias)


def test_si_una_combinacion_no_cumple_prueba_la_siguiente(monkeypatch):
    original = montador.montar_dia

    def sin_tostadas_con_jamon(catalogo, platos, *resto):
        if PLATOS["tostadas_jamon"] in platos:
            raise DiaImposible("finge que este día no cuadra")
        return original(catalogo, platos, *resto)

    monkeypatch.setattr(montador, "montar_dia", sin_tostadas_con_jamon)
    plan = montar_semana(CATALOGO, objetivos_semana(), 70)
    assert all(PLATOS["tostadas_jamon"].nombre not in platos_del_dia(d) for d in plan.dias)


def test_si_un_dia_no_tiene_solucion_dice_cual(monkeypatch):
    def nunca(*argumentos):
        raise DiaImposible("finge que no cuadra")

    monkeypatch.setattr(montador, "montar_dia", nunca)
    with pytest.raises(DiaImposible, match="lunes"):
        montar_semana(CATALOGO, objetivos_semana(), 70)


def test_sin_platos_para_un_momento_da_error_claro():
    # Pan (sin sustituto) y avena y copos de maíz (sustitutos entre sí) están en los 3 desayunos.
    with pytest.raises(DiaImposible, match="no quedan platos"):
        montar_semana(CATALOGO, objetivos_semana(), 70, ["pan_blanco", "avena", "cereales_maiz"])


def test_quitar_un_alimento_con_sustituto_lo_cambia_en_vez_de_quitar_el_plato():
    plan = montar_semana(CATALOGO, objetivos_semana(), 70, ["ternera_picada"])
    nombres = {c.nombre for d in plan.dias for c in d.comidas}
    alimentos = {a.nombre for d in plan.dias for c in d.comidas for a in c.alimentos}
    assert any(n.startswith(PLATOS["macarrones_bolonesa"].nombre + " (cambio:") for n in nombres)
    assert "Carne picada de ternera cocinada" not in alimentos


@pytest.mark.parametrize("cuantos", [0, 6, 8])
def test_sin_7_objetivos_da_error(cuantos):
    with pytest.raises(ValueError):
        montar_semana(CATALOGO, [objetivo(TipoDia.DESCANSO)] * cuantos, 70)


def test_combinaciones_ordenadas_pone_primero_lo_que_no_se_repite():
    desayunos = [PLATOS["tostadas_jamon"], PLATOS["avena_platano"]]
    comidas = [PLATOS["arroz_pollo"], PLATOS["macarrones_bolonesa"]]
    orden = combinaciones_ordenadas([desayunos, comidas], {"tostadas_jamon", "arroz_pollo"}, Counter())
    assert [p.id for p in orden[0]] == ["avena_platano", "macarrones_bolonesa"]
    assert [p.id for p in orden[-1]] == ["tostadas_jamon", "arroz_pollo"]


def test_combinaciones_ordenadas_a_igualdad_usa_lo_menos_visto():
    desayunos = [PLATOS["tostadas_jamon"], PLATOS["avena_platano"], PLATOS["tostadas_huevo"]]
    orden = combinaciones_ordenadas([desayunos], set(), Counter({"tostadas_jamon": 2, "avena_platano": 1}))
    assert [combo[0].id for combo in orden] == ["tostadas_huevo", "avena_platano", "tostadas_jamon"]


# --- horas según las sesiones (app/horario.py) ---

def test_montar_semana_pone_las_horas_de_cada_horario():
    partido = colocar_horas(Dia(sesiones=[Sesion(**sesion("partido", "18:00", 90, "fuerte"))]))
    horarios = [partido] + [HORARIO_HABITUAL] * 6
    plan = montar_semana(CATALOGO, objetivos_semana(), 70, horarios=horarios)
    lunes = [c.hora for c in plan.dias[0].comidas]
    assert set(partido.horas.values()) <= set(lunes)
    assert time(17, 30) not in lunes                     # la merienda se ha movido a las 17:00
    assert set(HORARIO_HABITUAL.horas.values()) <= {c.hora for c in plan.dias[1].comidas}


def test_montar_semana_exige_un_horario_por_dia():
    with pytest.raises(ValueError):
        montar_semana(CATALOGO, objetivos_semana(), 70, horarios=[HORARIO_HABITUAL] * 6)


def test_sin_huecos_para_extras_no_pierde_platos():
    # Un horario sin extras: el día que los necesita no puede ponerlos, pero tampoco pierde
    # ningún plato por el camino (antes zip() los cortaba sin avisar).
    sin_extras = Horario(horas=HORARIO_HABITUAL.horas, extras=[])
    try:
        dia = montar_dia(CATALOGO, DIA, objetivo(TipoDia.CARGA_MUY_ALTA, 90), 90, EXTRAS, sin_extras)
    except DiaImposible:
        return   # válido: sin extras no se llega; lo importante es no dar un día a medias
    assert len(dia.comidas) == 4
