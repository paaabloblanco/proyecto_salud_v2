"""Tests de app/catalogo.py: los datos del catálogo y el cálculo de macros."""

from datetime import time

import pytest
from pydantic import ValidationError

from app.catalogo import AlimentoCatalogo, Catalogo, Momento, Peso, cargar_catalogo

ARROZ = {"id": "arroz", "nombre": "Arroz", "grupo": "hidratos", "peso": "cocinado", "codigo_ciqual": "1",
         "hidratos_100g": 30, "proteina_100g": 3, "grasa_100g": 1}
POLLO = ARROZ | {"id": "pollo", "nombre": "Pollo", "grupo": "proteina",
                 "hidratos_100g": 0, "proteina_100g": 30, "grasa_100g": 2}


def plato(*ingredientes: tuple[str, float], id="arroz_pollo") -> dict:
    return {"id": id, "nombre": "Arroz con pollo", "momento": "comida",
            "ingredientes": [{"alimento": a, "cantidad_g": g} for a, g in ingredientes]}


# --- Cálculo ---

def test_racion_calcula_los_macros_por_regla_de_tres():
    racion = AlimentoCatalogo(**ARROZ).racion(250)
    assert (racion.hidratos_g, racion.proteina_g, racion.grasa_g) == pytest.approx((75, 7.5, 2.5))


@pytest.mark.parametrize("cantidad", [0, -50, 5000])
def test_racion_con_cantidad_absurda_da_error(cantidad):
    with pytest.raises(ValidationError):
        AlimentoCatalogo(**ARROZ).racion(cantidad)


def test_el_aceite_de_la_tabla_oficial_vale_aunque_sume_un_poco_mas_de_100():
    """CIQUAL: 99,9 g de grasa + 0,25 de proteína por 100 g. Es redondeo, no un error."""
    aceite = next(a for a in cargar_catalogo().alimentos if a.id == "aceite_oliva")
    assert aceite.racion(10).grasa_g == pytest.approx(9.99)


def test_servir_suma_los_ingredientes_del_plato():
    catalogo = Catalogo(alimentos=[ARROZ, POLLO], platos=[plato(("arroz", 200), ("pollo", 100))])
    comida = catalogo.servir(catalogo.platos[0], time(14))
    totales = comida.totales()
    assert comida.hora == time(14)
    assert [a.nombre for a in comida.alimentos] == ["Arroz", "Pollo"]
    assert (totales.hidratos_g, totales.proteina_g, totales.grasa_g) == pytest.approx((60, 36, 4))


# --- Un catálogo mal escrito no se carga ---

@pytest.mark.parametrize("alimentos, platos, mensaje", [
    ([ARROZ], [plato(("aroz", 200))], "no existen"),
    ([ARROZ, ARROZ], [], "ids repetidos"),
    ([ARROZ], [plato(("arroz", 100)), plato(("arroz", 200))], "ids repetidos"),
    ([ARROZ], [plato(("arroz", 100), ("arroz", 50))], "repite un ingrediente"),
    ([ARROZ, POLLO | {"nombre": "Arroz"}], [], "nombres de alimento repetidos"),
])
def test_catalogo_mal_escrito_da_error(alimentos, platos, mensaje):
    with pytest.raises(ValidationError, match=mensaje):
        Catalogo(alimentos=alimentos, platos=platos)


def test_minimo_mayor_que_la_racion_da_error():
    malo = plato(("arroz", 100))
    malo["ingredientes"][0]["minimo_g"] = 150
    with pytest.raises(ValidationError, match="mayor que su ración"):
        Catalogo(alimentos=[ARROZ], platos=[malo])


# --- Los datos de verdad ---

def test_todos_los_platos_reales_se_pueden_servir():
    catalogo = cargar_catalogo()
    for p in catalogo.platos:
        assert catalogo.servir(p, time(12)).totales().kcal() > 0


def test_hay_platos_para_cada_momento_del_dia():
    assert {p.momento for p in cargar_catalogo().platos} == set(Momento)


def test_no_hay_alimentos_sin_usar():
    catalogo = cargar_catalogo()
    usados = {i.alimento for p in catalogo.platos for i in p.ingredientes}
    assert usados == {a.id for a in catalogo.alimentos}


def test_comidas_y_cenas_llevan_hidratos_proteina_y_verdura():
    catalogo = cargar_catalogo()
    grupos = {a.id: a.grupo for a in catalogo.alimentos}
    for p in catalogo.platos:
        if p.momento in (Momento.COMIDA, Momento.CENA):
            assert {"hidratos", "proteina", "verdura"} <= {grupos[i.alimento] for i in p.ingredientes}, p.id


def test_alimento_sin_peso_no_se_carga():
    """Cada alimento tiene que decir cómo se pesa: no hay valor por defecto."""
    sin_peso = {k: v for k, v in ARROZ.items() if k != "peso"}
    with pytest.raises(ValidationError):
        AlimentoCatalogo(**sin_peso)


def test_el_arroz_y_la_pasta_se_pesan_cocinados():
    catalogo = cargar_catalogo()
    assert catalogo.alimento("arroz_cocido").peso is Peso.COCINADO
    assert catalogo.alimento("pasta_cocida").peso is Peso.COCINADO
    assert catalogo.alimento("pan_blanco").peso is Peso.TAL_CUAL


def test_alimento_por_id_y_por_nombre():
    catalogo = cargar_catalogo()
    assert catalogo.alimento("no_existe") is None
    assert catalogo.por_nombre()["Arroz blanco cocido"].id == "arroz_cocido"
    assert len(catalogo.por_nombre()) == len(catalogo.alimentos)
