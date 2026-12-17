"""Tests de app/montador.py: el ajuste de raciones de un día."""

import pytest

from app.calendario import TipoDia
from app.catalogo import Grupo, Momento, cargar_catalogo
from app.montador import FACTORES, HORAS, DiaImposible, adaptar_al_peso, distancia, escalar, justo_de_hidratos, montar_dia, redondear
from app.reglas import REGLAS_POR_DIA, Rango
from app.verificacion import problemas_dia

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
