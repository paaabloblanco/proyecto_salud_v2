"""Calculadora de pesaje: cuánto sudor se ha perdido en una sesión y cuánto reponer. Sin IA.

Método casero recomendado: pesarse antes y después (con poca ropa y seco), sumar lo bebido
durante la sesión y restar. Se toma 1 kg de peso perdido = 1 L de sudor.

Fuentes (docs/investigacion_nutricion.md, apartado de hidratación):
  - Perder menos del 2 % del peso en la sesión: ACSM 2016 (Thomas et al.); NATA 2017
    (McDermott et al., J Athl Train 52(9):877-895), grado A.
  - No terminar pesando más que al empezar: NATA 2017, grado A.
  - Después, beber el 125-150 % de lo perdido (1,25-1,5 L por kg) con algo salado: ACSM 2016.
  - Bebidas con sodio solo con más de 1,2 L/h de sudor, sudor muy salado o sesiones de más
    de 2 h: ACSM 2016 y NATA 2017.
PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA.
"""

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.reglas import Rango

PORCENTAJE_REFERENCIA = 2           # perder menos del 2 % del peso
FACTOR_REPONER = (1.25, 1.5)        # 125-150 % de lo perdido
TASA_SUDOR_ALTA_L_H = 1.2           # por encima, valorar una bebida con sodio
MINUTOS_SESION_LARGA = 120          # más de 2 h, ídem
# Freno a erratas, no una cifra nutricional: perder más del 10 % del peso en una sesión no es
# realista y casi siempre es un dato mal escrito (p. ej. 70 y 7,0).
PORCENTAJE_MAXIMO_CREIBLE = 10


class EntradaPesaje(BaseModel):
    model_config = ConfigDict(extra="forbid")

    peso_antes_kg: float = Field(ge=30, le=200)      # los mismos límites que el peso de la semana
    peso_despues_kg: float = Field(ge=30, le=200)
    bebido_l: float = Field(ge=0, le=10)             # 10 L en una sesión ya es un error
    duracion_min: int | None = Field(default=None, ge=1, le=360)   # opcional, para la tasa por hora

    @model_validator(mode="after")
    def diferencia_creible(self):
        cambio = abs(self.peso_antes_kg - self.peso_despues_kg) / self.peso_antes_kg * 100
        if cambio > PORCENTAJE_MAXIMO_CREIBLE:
            raise ValueError("La diferencia entre los dos pesos es demasiado grande: revisa los datos")
        return self


class ResultadoPesaje(BaseModel):
    perdida_kg: float           # negativo si ha terminado pesando más
    porcentaje: float           # de lo perdido sobre el peso de antes
    sudor_l: float              # perdido + bebido
    tasa_l_h: float | None      # solo si se da la duración
    reponer_l: Rango | None     # None si no ha perdido peso
    valoracion: str             # lo escribe el código, con la regla que aplica
    consejos: list[str]


def calcular_pesaje(entrada: EntradaPesaje) -> ResultadoPesaje:
    perdida = entrada.peso_antes_kg - entrada.peso_despues_kg
    porcentaje = perdida / entrada.peso_antes_kg * 100
    sudor = max(0.0, perdida + entrada.bebido_l)
    tasa = sudor / (entrada.duracion_min / 60) if entrada.duracion_min else None

    consejos = []
    if perdida > 0:
        reponer = Rango(minimo=perdida * FACTOR_REPONER[0], maximo=perdida * FACTOR_REPONER[1])
        consejos.append(
            f"En las próximas horas, bebe unos {reponer.minimo:.1f}–{reponer.maximo:.1f} L "
            "(125–150 % de lo perdido), con una comida que lleve algo salado."
        )
    else:
        reponer = None

    if perdida < 0:
        valoracion = ("Has terminado pesando más que al empezar: has bebido más de lo que has sudado. "
                      "La próxima vez bebe según la sed, sin forzarte.")
    # round(…, 6): 70 - 68,6 da 1,4000000000000057 por los decimales binarios; justo el 2 % es «no menos del 2 %».
    elif round(porcentaje, 6) < PORCENTAJE_REFERENCIA:
        valoracion = f"Has perdido menos del {PORCENTAJE_REFERENCIA} % de tu peso: dentro de la referencia."
    else:
        valoracion = (f"Has perdido el {PORCENTAJE_REFERENCIA} % de tu peso o más. La próxima vez intenta "
                      "beber algo más en los cambios y las pausas.")

    if (tasa is not None and tasa > TASA_SUDOR_ALTA_L_H) or (
        entrada.duracion_min is not None and entrada.duracion_min > MINUTOS_SESION_LARGA
    ):
        consejos.append("Sudas mucho o la sesión es larga: una bebida deportiva con sodio puede ayudarte.")
    consejos.append("Si has orinado entre las dos pesadas, el sudor real es algo menor que el calculado.")

    return ResultadoPesaje(
        perdida_kg=perdida,
        porcentaje=porcentaje,
        sudor_l=sudor,
        tasa_l_h=tasa,
        reponer_l=reponer,
        valoracion=valoracion,
        consejos=consejos,
    )


def leer_pesaje(formulario) -> dict:
    """Campos del formulario a un dict para EntradaPesaje. Acepta la coma decimal ("70,5") y
    pasa los vacíos a None. No valida: lo hace EntradaPesaje."""
    def campo(nombre):
        valor = formulario.get(nombre)
        if valor is None:
            return None
        texto = str(valor).strip().replace(",", ".")
        return texto or None

    return {
        "peso_antes_kg": campo("peso_antes_kg"),
        "peso_despues_kg": campo("peso_despues_kg"),
        "bebido_l": campo("bebido_l"),
        "duracion_min": campo("duracion_min"),
    }


MENSAJES_PESAJE = {
    "peso_antes_kg": "El peso de antes debe ser un número entre 30 y 200 kg.",
    "peso_despues_kg": "El peso de después debe ser un número entre 30 y 200 kg.",
    "bebido_l": "Lo bebido debe ser un número entre 0 y 10 litros (0 si no has bebido).",
    "duracion_min": "La duración debe ser un número entero de 1 a 360 minutos, o dejarse vacía.",
}
