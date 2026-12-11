import pytest

from app.calendario import TipoDia
from app.plan import DiaPlan, PlanSemana
from app.reglas import REGLAS_POR_DIA, ObjetivoDiaGramos, Rango
from app.verificacion import (
    fuera_de_rango,
    limites_mostrados,
    pista_ajuste,
    problemas_dia,
    problemas_plan,
    valor_mostrado,
)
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


# --- pista_ajuste: cuánto falta o sobra y a qué apuntar ---

PROTEINA = Rango(minimo=112, maximo=154)   # centro 133


@pytest.mark.parametrize("valor, esperado", [
    (100, "faltan 12 g; apunta a unos 133 g"),
    (160, "sobran 6 g; apunta a unos 133 g"),
    (111.6, "faltan 1 g; apunta a unos 133 g"),     # 0,4 redondeado hacia arriba, nunca "faltan 0"
    (154.01, "sobran 1 g; apunta a unos 133 g"),
    (0, "faltan 112 g; apunta a unos 133 g"),
])
def test_pista_ajuste(valor, esperado):
    assert pista_ajuste(valor, PROTEINA, "g") == esperado


def test_pista_ajuste_con_porcentaje():
    assert pista_ajuste(19, Rango(minimo=20, maximo=35), "% de la energía") == (
        "faltan 1 % de la energía; apunta a unos 28 % de la energía"
    )


# --- Redondeos para mostrar: nunca cambian la conclusión ---

@pytest.mark.parametrize("valor, esperado", [
    (19.6, 19),     # por debajo de 20: hacia abajo, no "20"
    (19.99, 19),
    (0, 0),
    (35.2, 36),     # por encima de 35: hacia arriba, no "35"
    (154.01, 155),
])
def test_valor_mostrado_se_redondea_hacia_fuera(valor, esperado):
    rango = Rango(minimo=20, maximo=35) if valor < 100 else PROTEINA
    assert valor_mostrado(valor, rango) == esperado


@pytest.mark.parametrize("minimo, maximo, esperado", [
    (112, 154, (112, 154)),
    (114.4, 157.3, (115, 157)),                        # hacia dentro
    (120.00000000000001, 165.0, (120, 165)),           # decimal binario: no 121
    (6.3, 6.3, (6, 6)),                                # más estrecho que un entero
])
def test_limites_mostrados_hacia_dentro(minimo, maximo, esperado):
    assert limites_mostrados(Rango(minimo=minimo, maximo=maximo)) == esperado


def test_grasa_justo_por_debajo_no_parece_dentro():
    # El caso real de la prueba con Gemini: 19,6 % se mostraba como "20 %; debe estar entre 20 y 35"
    dia = DiaPlan.model_validate(dia_plan_ejemplo())   # 21,9 % de grasa
    problemas = problemas_dia(dia, objetivo_a_mano(grasa=(21.95, 35)), "jueves")
    assert problemas == [
        "El jueves, grasa: 21 % de la energía; debe estar entre 22 y 35 "
        "(faltan 1 % de la energía; apunta a unos 28 % de la energía)."
    ]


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
    assert "faltan 137 g; apunta a unos 490 g" in problemas[0]   # 420 - 283 = 137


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
