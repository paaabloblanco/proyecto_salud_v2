"""Enseña los platos del catálogo y una semana de ejemplo (un día de cada tipo) con las raciones ajustadas.
Sin IA ni internet.

Uso, desde la raíz del proyecto y con el .venv activo:
    python -m scripts.ver_platos                 (70 kg)
    python -m scripts.ver_platos 80 avena atun_lata   (80 kg, sin esos alimentos)
Los alimentos se escriben con su id de app/datos/alimentos.json.
"""

import sys

from app.catalogo import cargar_catalogo
from app.montador import DiaImposible, montar_semana
from app.sustitucion import platos_sin_rechazados
from app.reglas import REGLAS_POR_DIA
from app.verificacion import NOMBRES_DIAS

sys.stdout.reconfigure(encoding="utf-8")   # las tildes, en la consola de Windows

peso_kg = float(sys.argv[1]) if len(sys.argv) > 1 else 70
rechazados = set(sys.argv[2:])
catalogo = cargar_catalogo()
desconocidos = rechazados - {a.id for a in catalogo.alimentos}
if desconocidos:
    raise SystemExit(f"Estos alimentos no están en el catálogo: {sorted(desconocidos)}")
disponibles = platos_sin_rechazados(catalogo, rechazados)

print("PLATOS DISPONIBLES")
for plato in disponibles:
    print(f"   [{plato.momento}] {plato.nombre}")

# Una semana de ejemplo con los 7 tipos de día, de lunes a domingo.
tipos = list(REGLAS_POR_DIA)
objetivos = [REGLAS_POR_DIA[tipo].calcular_gramos(peso_kg, tipo) for tipo in tipos]
try:
    plan = montar_semana(catalogo, objetivos, peso_kg, rechazados)
except DiaImposible as error:
    raise SystemExit(error)

for nombre, tipo, dia in zip(NOMBRES_DIAS, tipos, plan.dias):
    print(f"\n=== {nombre}: {tipo} ({peso_kg:.0f} kg) ===")
    for comida in dia.comidas:
        print(f"{comida.hora:%H:%M} {comida.nombre}")
        print("      " + ", ".join(f"{a.nombre} {a.cantidad_g:.0f} g" for a in comida.alimentos))
    t = dia.totales()
    print(f"TOTAL hidratos {t.hidratos_g:.0f} g, proteína {t.proteina_g:.0f} g, grasa {t.porcentaje_grasa():.0f} %")
