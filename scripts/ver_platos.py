"""Enseña los platos del catálogo y cómo queda un día de cada tipo con las raciones ajustadas.
Sin IA ni internet.

Uso, desde la raíz del proyecto y con el .venv activo:
    python -m scripts.ver_platos                 (70 kg)
    python -m scripts.ver_platos 80 avena atun_lata   (80 kg, sin esos alimentos)
Los alimentos se escriben con su id de app/datos/alimentos.json.
"""

import sys

from app.catalogo import Momento, cargar_catalogo
from app.montador import HORAS, DiaImposible, montar_dia
from app.reglas import REGLAS_POR_DIA

sys.stdout.reconfigure(encoding="utf-8")   # las tildes, en la consola de Windows

peso_kg = float(sys.argv[1]) if len(sys.argv) > 1 else 70
rechazados = set(sys.argv[2:])
catalogo = cargar_catalogo()
desconocidos = rechazados - {a.id for a in catalogo.alimentos}
if desconocidos:
    raise SystemExit(f"Estos alimentos no están en el catálogo: {sorted(desconocidos)}")
disponibles = catalogo.sin_rechazados(rechazados)

print("PLATOS DISPONIBLES")
for plato in disponibles:
    print(f"   [{plato.momento}] {plato.nombre}")

por_momento = [[p for p in disponibles if p.momento is m] for m in HORAS]
extras = [p for p in disponibles if p.momento is Momento.EXTRA]
if not all(por_momento):
    raise SystemExit("Sin esos alimentos no quedan platos para algún momento del día.")

for i, (tipo, regla) in enumerate(REGLAS_POR_DIA.items()):
    # Un plato distinto cada día, por turnos. Elegir bien la semana es el paso 3.
    platos = [opciones[i % len(opciones)] for opciones in por_momento]
    print(f"\n=== {tipo} ({peso_kg:.0f} kg) ===")
    try:
        dia = montar_dia(catalogo, platos, regla.calcular_gramos(peso_kg, tipo), peso_kg, extras)
    except DiaImposible as error:
        print("   ", error)
        continue
    for comida in dia.comidas:
        print(f"{comida.hora:%H:%M} {comida.nombre}")
        print("      " + ", ".join(f"{a.nombre} {a.cantidad_g:.0f} g" for a in comida.alimentos))
    t = dia.totales()
    print(f"TOTAL hidratos {t.hidratos_g:.0f} g, proteína {t.proteina_g:.0f} g, grasa {t.porcentaje_grasa():.0f} %")
