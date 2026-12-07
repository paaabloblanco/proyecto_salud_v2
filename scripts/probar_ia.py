"""Prueba manual de la IA con la clave de verdad (gasta una o dos llamadas).

Uso, desde la raíz del proyecto y con el .venv activo:
    python -m scripts.probar_ia
"""

import logging

from app.calendario import clasificar_semana
from app.ia import ErrorIA, generar_plan
from app.modelos import Dia, Semana, Sesion
from app.reglas import REGLAS_POR_DIA
from app.verificacion import NOMBRES_DIAS

# Semana de ejemplo: partido el sábado, gimnasio + pista el martes, descanso el domingo.
pista = {"tipo": "pista", "hora": "19:00", "duracion_min": 90, "intensidad": "media"}
semana = Semana(peso_kg=70, dias=[
    Dia(sesiones=[Sesion(**pista)]),
    Dia(sesiones=[Sesion(tipo="gimnasio", hora="10:00", duracion_min=60, intensidad="media"),
                  Sesion(**{**pista, "intensidad": "fuerte"})]),
    Dia(sesiones=[Sesion(**pista)]),
    Dia(sesiones=[Sesion(**{**pista, "intensidad": "fuerte"})]),
    Dia(sesiones=[Sesion(**{**pista, "intensidad": "suave", "duracion_min": 60})]),
    Dia(sesiones=[Sesion(tipo="partido", hora="18:00", duracion_min=90, intensidad="fuerte")]),
    Dia(),
])
logging.basicConfig(level=logging.INFO)  # para ver los avisos de app.ia

objetivos = [REGLAS_POR_DIA[t].calcular_gramos(semana.peso_kg, t) for t in clasificar_semana(semana)]

try:
    plan = generar_plan(semana, objetivos, rechazados=[])
except ErrorIA as error:
    print("ERROR:", error)
    raise SystemExit(1)

for nombre, dia, objetivo in zip(NOMBRES_DIAS, plan.dias, objetivos):
    t = dia.totales()
    print(f"\n{nombre.upper()} ({objetivo.tipo_dia}): "
          f"{t.hidratos_g:.0f} g hidratos, {t.proteina_g:.0f} g proteína, {t.porcentaje_grasa():.0f} % grasa")
    for comida in dia.comidas:
        alimentos = ", ".join(f"{a.nombre} {a.cantidad_g:.0f} g" for a in comida.alimentos)
        print(f"  {comida.hora:%H:%M} {comida.nombre}: {alimentos}")
