import pytest

from app.calendario import TipoDia
from app.plan import DiaPlan, PlanSemana
from app.reglas import REGLAS_POR_DIA, ObjetivoDiaGramos, Rango
from app.verificacion import fuera_de_rango, problemas_dia, problemas_plan
from tests.ayudas import dia_plan_ejemplo, plan_ejemplo

# El día de ejemplo: 283 g hidratos, 127 g proteína, 51 g grasa (21,9 % de la energía).
DIA = DiaPlan.model_validate(dia_plan_ejemplo())


def objetivo(tipo: TipoDia, peso_kg=70) -> ObjetivoDiaGramos:
    return REGLAS_POR_DIA[tipo].calcular_gramos(peso_kg, tipo)


def objetivo_a_mano(hidratos=(0, 1000), proteina=(0, 1000), grasa=(0, 100)) -> ObjetivoDiaGramos:
    return ObjetivoDiaGramos(
        tipo_dia=TipoDia.CARGA_MEDIA,
        rango_hidratos_g=Rango(minimo=hidratos[0], maximo=hidratos[1]),
        rango_proteina_g=Rango(minimo=proteina[0], maximo=proteina[1]),
        porcentaje_grasa=Rango(minimo=grasa[0], maximo=grasa[1]),
        motivo="prueba",
    )


# --- fuera_de_rango: los bordes cuentan como dentro ---

@pytest.mark.parametrize("valor, esperado", [(5, True), (6, False), (7, False), (8, False), (9, True)])
def test_fuera_de_rango(valor, esperado):
    assert fuera_de_rango(valor, Rango(minimo=6, maximo=8)) is esperado


# --- problemas_dia ---

def test_dia_de_ejemplo_cumple_carga_media_a_70_kg():
    # Carga media a 70 kg: hidratos 280-420, proteína 112-154, grasa 20-35 %
    assert problemas_dia(DIA, objetivo(TipoDia.CARGA_MEDIA), "lunes") == []


def test_dia_de_ejemplo_no_cumple_partido_por_hidratos():
    # Partido a 70 kg: hidratos 420-560 -> 283 se queda corto
    problemas = problemas_dia(DIA, objetivo(TipoDia.PARTIDO), "sábado")
    assert len(problemas) == 1
    assert "sábado" in problemas[0]
    assert "hidratos" in problemas[0]
    assert "420" in problemas[0] and "560" in problemas[0]


def test_proteina_por_encima_del_maximo():
    problemas = problemas_dia(DIA, objetivo_a_mano(proteina=(50, 100)), "lunes")
    assert len(problemas) == 1
    assert "proteína" in problemas[0]


def test_grasa_por_debajo_del_porcentaje():
    problemas = problemas_dia(DIA, objetivo_a_mano(grasa=(25, 35)), "lunes")
    assert len(problemas) == 1
    assert "grasa" in problemas[0]
    assert "% de la energía" in problemas[0]


def test_varios_problemas_en_un_dia():
    problemas = problemas_dia(DIA, objetivo_a_mano(hidratos=(400, 500), proteina=(150, 200), grasa=(30, 35)), "lunes")
    assert len(problemas) == 3


def test_justo_en_el_minimo_cumple():
    assert problemas_dia(DIA, objetivo_a_mano(hidratos=(283, 300), proteina=(127, 130)), "lunes") == []


# --- problemas_plan ---

def test_plan_de_ejemplo_cumple_semana_de_carga_media():
    plan = PlanSemana.model_validate(plan_ejemplo())
    assert problemas_plan(plan, [objetivo(TipoDia.CARGA_MEDIA)] * 7) == []


def test_plan_nombra_el_dia_que_falla():
    plan = PlanSemana.model_validate(plan_ejemplo())
    objetivos = [objetivo(TipoDia.CARGA_MEDIA)] * 7
    objetivos[5] = objetivo(TipoDia.PARTIDO)
    problemas = problemas_plan(plan, objetivos)
    assert len(problemas) == 1
    assert problemas[0].startswith("El sábado")


def test_plan_con_objetivos_de_menos_da_error():
    plan = PlanSemana.model_validate(plan_ejemplo())
    with pytest.raises(ValueError):
        problemas_plan(plan, [objetivo(TipoDia.CARGA_MEDIA)] * 6)
