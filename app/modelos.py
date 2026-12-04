from pydantic import BaseModel, model_validator,Field
from enum import StrEnum
from datetime import time

class TipoSesion(StrEnum):
    PISTA = "pista"
    GIMNASIO = "gimnasio"
    PARTIDO = "partido"


class Intensidad(StrEnum):
    SUAVE = "suave"
    MEDIA = "media"
    FUERTE = "fuerte"


class Sesion(BaseModel):
    tipo: TipoSesion
    hora: time
    # Duración en minutos. Mínimo 1: una sesión de 0 min no existe.
    # Máximo 360 (6 h): irreal, pero frena errores como escribir segundos.
    duracion_min: int = Field(ge=1, le=360)
    # El jugador elige UNA forma de dar la intensidad: el nivel o el RPE.
    # Se guarda lo que escribió (el RPE no se pierde) y se convierte con nivel().
    intensidad: Intensidad | None = None
    rpe: int | None = Field(default=None, ge=1, le=10)

    @model_validator(mode="after")
    def comprobar_intensidad(self):
        if self.intensidad is None and self.rpe is None:
            raise ValueError("La sesión necesita intensidad o RPE")
        if self.intensidad is not None and self.rpe is not None:
            raise ValueError("Da la intensidad o el RPE, no los dos")
        return self

    def nivel(self) -> Intensidad:
        """Intensidad en 3 niveles. RPE 1-3 suave, 4-6 media, 7-10 fuerte."""
        if self.intensidad is not None:
            return self.intensidad
        if self.rpe <= 3:
            return Intensidad.SUAVE
        if self.rpe <= 6:
            return Intensidad.MEDIA
        return Intensidad.FUERTE


def minuto_del_dia(hora: time) -> float:
    """Minutos desde las 00:00 (19:30 -> 1170). Los segundos cuentan como fracción."""
    return hora.hour * 60 + hora.minute + hora.second / 60


class Dia(BaseModel):
    # De 0 a 3 sesiones. Lista vacía = descanso.
    sesiones: list[Sesion] = Field(default_factory=list, max_length=3)

    @model_validator(mode="after")
    def comprobar_que_no_se_solapan(self):
        # Se ordenan por hora y se compara cada sesión con la siguiente:
        # si una empieza antes de que acabe la anterior, se solapan.
        # Acabar a las 20:30 y empezar otra a las 20:30 sí vale.
        # Empezar a la misma hora también es solaparse (la duración mínima es 1 min).
        # No se comprueba el cruce de medianoche con el día siguiente.
        ordenadas = sorted(self.sesiones, key=lambda sesion: sesion.hora)
        for anterior, siguiente in zip(ordenadas, ordenadas[1:]):
            if minuto_del_dia(siguiente.hora) < minuto_del_dia(anterior.hora) + anterior.duracion_min:
                raise ValueError(
                    f"Las sesiones de las {anterior.hora:%H:%M} y las {siguiente.hora:%H:%M} se solapan"
                )
        return self


class Semana(BaseModel):
    dias: list[Dia] = Field(min_length=7, max_length=7)
    # Límites del peso: mínimo ___ porque ___; máximo ___ porque ___
    peso_kg: float = Field(ge=30, le=200)
