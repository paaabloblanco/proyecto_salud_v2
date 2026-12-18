"""Tests de app/sustitucion.py: cambiar ingredientes por otros de una lista cerrada."""

import pytest

from app.catalogo import Catalogo, Grupo, cargar_catalogo
from app.plan import MAX_GRAMOS_ALIMENTO, MAX_LARGO_NOMBRE
from app.sustitucion import (
    SustitutosMalEscritos, adaptar_plato, cantidad_equivalente, cargar_sustitutos, comprobar_sustitutos,
    platos_sin_rechazados,
)

CATALOGO = cargar_catalogo()
SUSTITUTOS = cargar_sustitutos()
ALIMENTO = {a.id: a for a in CATALOGO.alimentos}
PLATO = {p.id: p for p in CATALOGO.platos}


def ids(plato) -> list[str]:
    return [i.alimento for i in plato.ingredientes]


def macro(plato, campo: str) -> float:
    return sum(getattr(ALIMENTO[i.alimento], campo) * i.cantidad_g / 100 for i in plato.ingredientes)


# --- La lista de sustitutos ---

def test_los_sustitutos_reales_son_correctos():
    comprobar_sustitutos(SUSTITUTOS, CATALOGO)   # no lanza
    assert "avena" in SUSTITUTOS


@pytest.mark.parametrize("malos, mensaje", [
    ({"avena": ["no_existe"]}, "no existe"),
    ({"no_existe": ["avena"]}, "no existe"),
    ({"avena": ["avena"]}, "repiten o lo incluyen"),
    ({"avena": ["cereales_maiz", "cereales_maiz"]}, "repiten o lo incluyen"),
    ({"avena": ["pollo_plancha"]}, "mismo grupo"),
])
def test_sustitutos_mal_escritos_dan_error(malos, mensaje):
    with pytest.raises(SustitutosMalEscritos, match=mensaje):
        comprobar_sustitutos(malos, CATALOGO)


# --- Un plato ---

def test_plato_sin_rechazados_no_cambia():
    assert adaptar_plato(PLATO["arroz_pollo"], {"avena"}, CATALOGO, SUSTITUTOS) is PLATO["arroz_pollo"]


def test_cambia_el_rechazado_por_su_primer_sustituto_y_lo_dice_el_nombre():
    plato = adaptar_plato(PLATO["avena_platano"], {"avena"}, CATALOGO, SUSTITUTOS)
    assert "avena" not in ids(plato) and "cereales_maiz" in ids(plato)
    assert plato.nombre.endswith("(cambio: copos de maíz sin azúcar)")
    assert plato.id == "avena_platano"     # mismo id: la variedad de la semana lo trata igual


def test_conserva_los_hidratos_al_cambiar_un_hidrato():
    original = PLATO["arroz_pollo"]
    plato = adaptar_plato(original, {"arroz_cocido"}, CATALOGO, SUSTITUTOS)
    assert ids(plato)[0] == "pasta_cocida"
    assert macro(plato, "hidratos_100g") == pytest.approx(macro(original, "hidratos_100g"))


def test_conserva_la_proteina_y_el_minimo_al_cambiar_una_proteina():
    plato = adaptar_plato(PLATO["arroz_pollo"], {"pollo_plancha"}, CATALOGO, SUSTITUTOS)
    nuevo = next(i for i in plato.ingredientes if i.alimento == "ternera_picada")
    pollo, ternera = ALIMENTO["pollo_plancha"], ALIMENTO["ternera_picada"]
    assert nuevo.cantidad_g * ternera.proteina_100g == pytest.approx(150 * pollo.proteina_100g)
    assert nuevo.minimo_g * ternera.proteina_100g == pytest.approx(100 * pollo.proteina_100g)


def test_si_el_primer_sustituto_tambien_se_rechaza_usa_el_siguiente():
    plato = adaptar_plato(PLATO["arroz_pollo"], {"pollo_plancha", "ternera_picada"}, CATALOGO, SUSTITUTOS)
    assert "merluza_cocinada" in ids(plato)


def test_no_usa_un_sustituto_que_ya_esta_en_el_plato():
    # Pimiento -> tomate; cebolla -> pimiento. Si se quitan los dos, la cebolla no puede
    # acabar en pimiento (rechazado) ni el plato repetir ingrediente.
    plato = adaptar_plato(PLATO["arroz_pollo"], {"pimiento", "cebolla"}, CATALOGO, SUSTITUTOS)
    assert plato is None or len(set(ids(plato))) == len(ids(plato))


def test_sin_sustituto_valido_el_plato_se_descarta():
    assert adaptar_plato(PLATO["tostadas_jamon"], {"pan_blanco"}, CATALOGO, SUSTITUTOS) is None


def test_la_cantidad_nunca_pasa_del_maximo():
    assert cantidad_equivalente(1000, ALIMENTO["patata_asada"], ALIMENTO["arroz_cocido"]) <= MAX_GRAMOS_ALIMENTO


def test_en_grupos_sin_macro_principal_se_dejan_los_mismos_gramos():
    assert cantidad_equivalente(180, ALIMENTO["naranja"], ALIMENTO["manzana"]) == 180


def test_el_nombre_nunca_pasa_del_maximo():
    for plato in CATALOGO.platos:
        rechazados = {i.alimento for i in plato.ingredientes if i.alimento in SUSTITUTOS}
        adaptado = adaptar_plato(plato, rechazados, CATALOGO, SUSTITUTOS)
        if adaptado is not None:
            assert len(adaptado.nombre) <= MAX_LARGO_NOMBRE


# --- Todos los platos ---

@pytest.mark.parametrize("rechazado", [a.id for a in CATALOGO.alimentos])
def test_ningun_plato_adaptado_lleva_un_rechazado(rechazado):
    for plato in platos_sin_rechazados(CATALOGO, {rechazado}):
        assert rechazado not in ids(plato)
        assert len(set(ids(plato))) == len(ids(plato))


def test_quitar_la_avena_ya_no_quita_platos():
    """Antes, quitar la avena eliminaba dos platos; ahora se cambia por copos de maíz."""
    assert len(platos_sin_rechazados(CATALOGO, {"avena"})) == len(CATALOGO.platos)
    assert len(CATALOGO.sin_rechazados({"avena"})) < len(CATALOGO.platos)


def test_cada_sustituto_es_de_su_grupo_en_los_platos_adaptados():
    for rechazado in SUSTITUTOS:
        for plato in platos_sin_rechazados(CATALOGO, {rechazado}):
            original = PLATO[plato.id]
            for viejo, nuevo in zip(ids(original), ids(plato)):
                assert ALIMENTO[viejo].grupo is ALIMENTO[nuevo].grupo


def test_catalogo_sin_platos_da_lista_vacia():
    vacio = Catalogo(alimentos=CATALOGO.alimentos, platos=[])
    assert platos_sin_rechazados(vacio, {"avena"}, {}) == []


def test_con_otro_catalogo_un_sustituto_que_no_existe_se_ignora():
    """Lo encontró /code-review: daba KeyError con un catálogo sin copos de maíz."""
    plato = PLATO["avena_platano"]
    usados = {i.alimento for i in plato.ingredientes}
    pequeno = Catalogo(alimentos=[a for a in CATALOGO.alimentos if a.id in usados], platos=[plato])
    assert adaptar_plato(plato, {"avena"}, pequeno, SUSTITUTOS) is None          # se descarta
    assert platos_sin_rechazados(pequeno, {"avena"}) == []
