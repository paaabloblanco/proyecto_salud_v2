"""Catálogo de alimentos y platos. Los macros salen de tablas oficiales, no de la IA.

Fuente de los nutrientes: "Anses. 2025. Ciqual French food composition table" (Licencia
Abierta; hay que citarla). Son valores por 100 g, tal como se come el alimento (arroz
cocido, pollo ya hecho). Convenios al copiarlos:
  - Proteína: nitrógeno x 6,25. Hidratos: sin contar la fibra. Como en las etiquetas de la UE.
  - "Trazas" y "< 0,5" se guardan como 0.

Los platos y sus raciones son una propuesta propia,
PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA.
"""

import json
from datetime import time
from enum import StrEnum
from functools import cache
from pathlib import Path

from pydantic import Field, model_validator

from app.plan import MAX_ALIMENTOS_POR_COMIDA, MAX_GRAMOS_ALIMENTO, MAX_LARGO_NOMBRE, Alimento, Comida, ModeloEstricto

CARPETA_DATOS = Path(__file__).parent / "datos"


class Grupo(StrEnum):
    """Papel del alimento en el plato. Servirá para cambiar un ingrediente por otro parecido."""
    HIDRATOS = "hidratos"
    PROTEINA = "proteina"
    LACTEO = "lacteo"
    VERDURA = "verdura"
    FRUTA = "fruta"
    GRASA = "grasa"
    DULCE = "dulce"


class Peso(StrEnum):
    """Cómo se pesa la cantidad del plan. Casi todo el mundo pesa el arroz y la pasta en crudo:
    "250 g de arroz" sin más puede llevar a comer unas 2,5 veces más (decisiones.md, 2026-12-17)."""
    COCINADO = "cocinado"   # ya hecho: arroz cocido, pollo a la plancha...
    TAL_CUAL = "tal_cual"   # como se compra o se sirve: pan, yogur, fruta, aceite...


class Momento(StrEnum):
    DESAYUNO = "desayuno"
    COMIDA = "comida"
    MERIENDA = "merienda"
    CENA = "cena"
    EXTRA = "extra"   # tentempié rico en hidratos para los días que piden más


class AlimentoCatalogo(ModeloEstricto):
    id: str = Field(min_length=1)
    nombre: str = Field(min_length=1, max_length=MAX_LARGO_NOMBRE)
    grupo: Grupo
    peso: Peso
    codigo_ciqual: str = Field(min_length=1)   # para poder comprobar cada cifra en la tabla
    hidratos_100g: float = Field(ge=0, le=100)
    proteina_100g: float = Field(ge=0, le=100)
    grasa_100g: float = Field(ge=0, le=100)

    def racion(self, cantidad_g: float) -> Alimento:
        """Este alimento en una cantidad concreta, con los macros calculados (regla de tres)."""
        return Alimento(
            nombre=self.nombre,
            cantidad_g=cantidad_g,
            hidratos_g=self.hidratos_100g * cantidad_g / 100,
            proteina_g=self.proteina_100g * cantidad_g / 100,
            grasa_g=self.grasa_100g * cantidad_g / 100,
        )


class Ingrediente(ModeloEstricto):
    alimento: str   # id de AlimentoCatalogo
    cantidad_g: float = Field(gt=0, le=MAX_GRAMOS_ALIMENTO)
    # Al ajustar raciones no se baja de aquí: un plato principal con 75 g de pollo queda raro.
    minimo_g: float = Field(default=0, ge=0)

    @model_validator(mode="after")
    def minimo_no_supera_la_racion(self):
        if self.minimo_g > self.cantidad_g:
            raise ValueError(f"El mínimo de '{self.alimento}' es mayor que su ración")
        return self


class Plato(ModeloEstricto):
    id: str = Field(min_length=1)
    nombre: str = Field(min_length=1, max_length=MAX_LARGO_NOMBRE)
    momento: Momento
    ingredientes: list[Ingrediente] = Field(min_length=1, max_length=MAX_ALIMENTOS_POR_COMIDA)


class Catalogo(ModeloEstricto):
    alimentos: list[AlimentoCatalogo]
    platos: list[Plato]

    @model_validator(mode="after")
    def referencias_correctas(self):
        # Una errata en un id se descubre al cargar el catálogo, no a mitad de un plan.
        ids = [a.id for a in self.alimentos]
        ids_platos = [p.id for p in self.platos]
        if len(set(ids)) != len(ids) or len(set(ids_platos)) != len(ids_platos):
            raise ValueError("Hay ids repetidos en el catálogo")
        # El plan guarda el nombre del alimento; para volver a su id, el nombre no se puede repetir.
        nombres = [a.nombre for a in self.alimentos]
        if len(set(nombres)) != len(nombres):
            raise ValueError("Hay nombres de alimento repetidos en el catálogo")
        for plato in self.platos:
            usados = [i.alimento for i in plato.ingredientes]
            if len(set(usados)) != len(usados):
                raise ValueError(f"El plato '{plato.id}' repite un ingrediente")
            desconocidos = set(usados) - set(ids)
            if desconocidos:
                raise ValueError(f"El plato '{plato.id}' usa alimentos que no existen: {sorted(desconocidos)}")
        return self

    def alimento(self, id_: str) -> AlimentoCatalogo | None:
        """El alimento con ese id, o None si no existe."""
        return next((a for a in self.alimentos if a.id == id_), None)

    def por_nombre(self) -> dict[str, AlimentoCatalogo]:
        """Nombre -> alimento, para saber de qué alimento del catálogo sale cada línea del plan."""
        return {a.nombre: a for a in self.alimentos}

    def sin_rechazados(self, rechazados: set[str]) -> list[Plato]:
        """Platos que no llevan ningún alimento rechazado (ids). Es para GUSTOS: las alergias
        las para antes el filtro de seguridad, y entonces no se genera ningún plan."""
        return [p for p in self.platos if not rechazados & {i.alimento for i in p.ingredientes}]

    def servir(self, plato: Plato, hora: time) -> Comida:
        """Convierte un plato en una Comida del plan, con los macros ya calculados."""
        por_id = {a.id: a for a in self.alimentos}
        return Comida(
            nombre=plato.nombre,
            hora=hora,
            alimentos=[por_id[i.alimento].racion(i.cantidad_g) for i in plato.ingredientes],
        )


@cache   # los archivos no cambian mientras la app está en marcha: se leen una sola vez
def cargar_catalogo() -> Catalogo:
    def leer(nombre: str) -> list[dict]:
        return json.loads((CARPETA_DATOS / nombre).read_text(encoding="utf-8"))

    return Catalogo(alimentos=leer("alimentos.json"), platos=leer("platos.json"))
