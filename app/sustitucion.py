"""Cambia los ingredientes que no gustan por otros de una lista cerrada. Sin IA (paso 5, sistema A).

Cómo funciona:
  1. Cada alimento tiene sus sustitutos en app/datos/sustitutos.json, del mismo grupo y en
     orden de preferencia. Se usa el primero que no esté rechazado ni esté ya en el plato.
  2. La cantidad conserva el macro principal del grupo: los mismos gramos de hidratos si es
     un hidrato, de proteína si es una proteína y de grasa si es una grasa. En los demás
     grupos (verdura, fruta, lácteo, dulce) se dejan los mismos gramos.
  3. Si un ingrediente rechazado no tiene sustituto válido, el plato se descarta.
  4. Después, el montador ajusta las raciones y verifica el día, como con cualquier plato.

La lista de sustitutos es una propuesta propia, PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA.
"""

import json
from functools import cache

from app.catalogo import CARPETA_DATOS, AlimentoCatalogo, Catalogo, Grupo, Ingrediente, Plato
from app.plan import MAX_GRAMOS_ALIMENTO, MAX_LARGO_NOMBRE

# Macro que se conserva al cambiar un alimento de cada grupo.
MACRO_DEL_GRUPO = {
    Grupo.HIDRATOS: "hidratos_100g",
    Grupo.PROTEINA: "proteina_100g",
    Grupo.GRASA: "grasa_100g",
}


class SustitutosMalEscritos(ValueError):
    """Error en sustitutos.json: se descubre al cargar, no a mitad de un plan."""


def comprobar_sustitutos(sustitutos: dict[str, list[str]], catalogo: Catalogo) -> None:
    grupos = {a.id: a.grupo for a in catalogo.alimentos}
    for alimento, opciones in sustitutos.items():
        if alimento not in grupos or any(o not in grupos for o in opciones):
            raise SustitutosMalEscritos(f"'{alimento}' o alguno de sus sustitutos no existe")
        if alimento in opciones or len(set(opciones)) != len(opciones):
            raise SustitutosMalEscritos(f"Los sustitutos de '{alimento}' se repiten o lo incluyen a él")
        if any(grupos[o] is not grupos[alimento] for o in opciones):
            raise SustitutosMalEscritos(f"Los sustitutos de '{alimento}' deben ser de su mismo grupo")


@cache
def cargar_sustitutos() -> dict[str, list[str]]:
    from app.catalogo import cargar_catalogo   # aquí, para no cargar el catálogo al importar

    datos = json.loads((CARPETA_DATOS / "sustitutos.json").read_text(encoding="utf-8"))
    sustitutos = {k: v for k, v in datos.items() if not k.startswith("_")}
    comprobar_sustitutos(sustitutos, cargar_catalogo())
    return sustitutos


def cantidad_equivalente(cantidad_g: float, viejo: AlimentoCatalogo, nuevo: AlimentoCatalogo) -> float:
    """Gramos del alimento nuevo con el mismo macro principal que tenía el viejo, sin pasar
    del máximo por alimento."""
    macro = MACRO_DEL_GRUPO.get(viejo.grupo)
    if macro is None or getattr(nuevo, macro) == 0:
        return cantidad_g
    return min(cantidad_g * getattr(viejo, macro) / getattr(nuevo, macro), MAX_GRAMOS_ALIMENTO)


def nombre_con_cambios(plato: Plato, cambios: list[tuple[AlimentoCatalogo, AlimentoCatalogo]]) -> str:
    """El nombre del plato dice qué lleva ahora: "Avena con leche... (cambio: copos de maíz sin azúcar)".
    Si no cabe en MAX_LARGO_NOMBRE, solo "(con cambios)": la lista de alimentos ya enseña cuáles."""
    detalle = ", ".join(n.nombre.lower() for _, n in cambios)
    nombre = f"{plato.nombre} (cambio: {detalle})"
    return nombre if len(nombre) <= MAX_LARGO_NOMBRE else f"{plato.nombre} (con cambios)"[:MAX_LARGO_NOMBRE]


def adaptar_plato(
    plato: Plato, rechazados: set[str], catalogo: Catalogo, sustitutos: dict[str, list[str]]
) -> Plato | None:
    """El plato sin los rechazados: igual si no lleva ninguno, con sus sustitutos si los hay,
    o None si algún rechazado no tiene sustituto válido."""
    usados = {i.alimento for i in plato.ingredientes}
    if not usados & rechazados:
        return plato
    por_id = {a.id: a for a in catalogo.alimentos}
    ingredientes: list[Ingrediente] = []
    cambios = []
    for ingrediente in plato.ingredientes:
        if ingrediente.alimento not in rechazados:
            ingredientes.append(ingrediente)
            continue
        # o in por_id: con un catálogo distinto del de siempre, un sustituto puede no existir.
        opcion = next((o for o in sustitutos.get(ingrediente.alimento, [])
                       if o in por_id and o not in rechazados and o not in usados), None)
        if opcion is None:
            return None
        viejo, nuevo = por_id[ingrediente.alimento], por_id[opcion]
        cantidad = cantidad_equivalente(ingrediente.cantidad_g, viejo, nuevo)
        minimo = min(cantidad_equivalente(ingrediente.minimo_g, viejo, nuevo), cantidad)
        ingredientes.append(Ingrediente(alimento=opcion, cantidad_g=cantidad, minimo_g=minimo))
        usados.add(opcion)   # dos rechazados no pueden acabar en el mismo sustituto
        cambios.append((viejo, nuevo))
    return plato.model_copy(update={"ingredientes": ingredientes, "nombre": nombre_con_cambios(plato, cambios)})


def platos_sin_rechazados(
    catalogo: Catalogo, rechazados: set[str], sustitutos: dict[str, list[str]] | None = None
) -> list[Plato]:
    """Todos los platos que se pueden servir sin los rechazados, ya adaptados. Para GUSTOS: las
    alergias las para antes el filtro de seguridad, y entonces no se genera ningún plan."""
    sustitutos = cargar_sustitutos() if sustitutos is None else sustitutos
    adaptados = (adaptar_plato(p, rechazados, catalogo, sustitutos) for p in catalogo.platos)
    return [p for p in adaptados if p is not None]
