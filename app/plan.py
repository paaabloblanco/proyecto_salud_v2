"""Forma del plan semanal que devuelve la IA.

La respuesta de la IA es una entrada NO CONFIABLE: este modelo comprueba su forma
(campos, tipos, tamaños) y rechaza los campos de más (extra="forbid"). Que el plan
cumpla los objetivos nutricionales lo comprueba aparte la verificación de dominio.

v0.1: sin catálogo de alimentos, los macros de cada alimento los estima la IA y el
código los suma y los compara con los rangos. Los sustituirá el catálogo de
platos con macros de CIQUAL (app/catalogo.py; decisiones.md, 2026-12-12).
"""

from datetime import time

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Límites de tamaño: frenan respuestas desbocadas o manipuladas, no son reglas de nutrición.
MAX_LARGO_NOMBRE = 80
MAX_ALIMENTOS_POR_COMIDA = 12
MIN_COMIDAS_POR_DIA = 3
MAX_COMIDAS_POR_DIA = 7
MAX_GRAMOS_ALIMENTO = 1500
# Las tablas oficiales redondean cada nutriente por separado: el aceite de CIQUAL suma 100,15 g por 100 g.
MARGEN_REDONDEO = 1.005

KCAL_POR_G_HIDRATOS = 4
KCAL_POR_G_PROTEINA = 4
KCAL_POR_G_GRASA = 9


class ModeloEstricto(BaseModel):
    # Un campo que no esperamos es señal de que algo va mal: se rechaza, no se ignora.
    model_config = ConfigDict(extra="forbid")


class Macros(ModeloEstricto):
    hidratos_g: float = Field(ge=0)
    proteina_g: float = Field(ge=0)
    grasa_g: float = Field(ge=0)

    def kcal(self) -> float:
        return (self.hidratos_g * KCAL_POR_G_HIDRATOS
                + self.proteina_g * KCAL_POR_G_PROTEINA
                + self.grasa_g * KCAL_POR_G_GRASA)

    def porcentaje_grasa(self) -> float:
        """% de la energía que viene de la grasa. 0 si no hay energía (evita dividir entre 0)."""
        energia = self.kcal()
        if energia == 0:
            return 0.0
        return self.grasa_g * KCAL_POR_G_GRASA / energia * 100

    def __add__(self, otro: "Macros") -> "Macros":
        return Macros(
            hidratos_g=self.hidratos_g + otro.hidratos_g,
            proteina_g=self.proteina_g + otro.proteina_g,
            grasa_g=self.grasa_g + otro.grasa_g,
        )


CERO = Macros(hidratos_g=0, proteina_g=0, grasa_g=0)


class Alimento(ModeloEstricto):
    # El orden de los campos es el orden en que la IA los escribe: primero qué alimento
    # y cuánto, y después sus macros (estimar los gramos antes de elegir el alimento no tiene sentido).
    nombre: str = Field(min_length=1, max_length=MAX_LARGO_NOMBRE)
    cantidad_g: float = Field(gt=0, le=MAX_GRAMOS_ALIMENTO)
    hidratos_g: float = Field(ge=0)
    proteina_g: float = Field(ge=0)
    grasa_g: float = Field(ge=0)

    @model_validator(mode="after")
    def macros_caben_en_la_cantidad(self):
        # 100 g de arroz no pueden tener 150 g de hidratos: un alimento no tiene más
        # gramos de nutrientes que gramos totales.
        if self.hidratos_g + self.proteina_g + self.grasa_g > self.cantidad_g * MARGEN_REDONDEO:
            raise ValueError(f"Los macros de '{self.nombre}' suman más que su cantidad")
        return self

    def macros(self) -> Macros:
        return Macros(hidratos_g=self.hidratos_g, proteina_g=self.proteina_g, grasa_g=self.grasa_g)


class Comida(ModeloEstricto):
    nombre: str = Field(min_length=1, max_length=MAX_LARGO_NOMBRE)  # "Desayuno", "Cena"...
    hora: time
    alimentos: list[Alimento] = Field(min_length=1, max_length=MAX_ALIMENTOS_POR_COMIDA)

    def totales(self) -> Macros:
        return sum((a.macros() for a in self.alimentos), CERO)


class DiaPlan(ModeloEstricto):
    comidas: list[Comida] = Field(min_length=MIN_COMIDAS_POR_DIA, max_length=MAX_COMIDAS_POR_DIA)

    @model_validator(mode="after")
    def comidas_en_orden(self):
        horas = [c.hora for c in self.comidas]
        if horas != sorted(horas):
            raise ValueError("Las comidas del día deben ir en orden de hora")
        return self

    def totales(self) -> Macros:
        return sum((c.totales() for c in self.comidas), CERO)

    def nombres_alimentos(self) -> set[str]:
        return {a.nombre for c in self.comidas for a in c.alimentos}


class PlanSemana(ModeloEstricto):
    dias: list[DiaPlan] = Field(min_length=7, max_length=7)  # 0 = lunes
