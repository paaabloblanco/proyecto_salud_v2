from pydantic import BaseModel, model_validator,Field
from enum import StrEnum
from datetime import time

class TipoActividad(StrEnum):
    PARTIDO = "partido"
    ENTRENO_FUERTE = "entreno_fuerte"
    ENTRENO_SUAVE  = "entreno_suave"
    DESCANSO = "descanso"

class Dia(BaseModel):
    hora:time|None = None
    actividad:TipoActividad

    @model_validator(mode="after")
    def comprobar_hora(self):
        if self.actividad in {TipoActividad.ENTRENO_FUERTE , 
                              TipoActividad.ENTRENO_SUAVE,
                                TipoActividad.PARTIDO} and self.hora is None : 
            raise ValueError(f"{self.actividad} necesita una hora")
        
        elif self.actividad is TipoActividad.DESCANSO and self.hora is not None : 
            raise ValueError("Descanso no puede llevar hora")
        return self

class Semana(BaseModel):
    dias: list[Dia] = Field(min_length=7, max_length=7)
    # Límites del peso: mínimo ___ porque ___; máximo ___ porque ___
    peso_kg: float = Field(ge=30, le=200)


# ---------- Paso 4b: sesiones ----------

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
