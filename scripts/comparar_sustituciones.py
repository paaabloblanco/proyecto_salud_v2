"""Compara las sustituciones de las reglas (sistema A) con las de la IA (sistema B).
Gasta UNA llamada a la IA por caso (hasta 2 si la primera respuesta no vale): unos 25 en total.

Uso, desde la raíz del proyecto y con el .venv activo:
    python -m scripts.comparar_sustituciones                (todos los casos, con IA)
    python -m scripts.comparar_sustituciones --sin-ia       (solo las reglas: gratis, para ver los casos)

Escribe comparacion_sustituciones.csv en la raíz (no se sube: está en .gitignore). Las columnas
"te_vale_A" y "te_vale_B" se rellenan A MANO, con sí o no: ¿la comería así un jugador?
Después, en decisiones.md: validez, cuántas te valen de cada sistema, tiempo y si la IA se queda.
"""

import csv
import sys
import time
from itertools import zip_longest

from app.catalogo import Momento, cargar_catalogo
from app.ia import ErrorIA
from app.ia_sustitucion import VERSION_PROMPT, elegir_sustituto, opciones
from app.sustitucion import adaptar_plato, cargar_sustitutos

sys.stdout.reconfigure(encoding="utf-8")   # las tildes, en la consola de Windows

MAX_CASOS = 25
ARCHIVO = "comparacion_sustituciones.csv"


def casos(catalogo) -> list[tuple]:
    """(plato, ingrediente rechazado) de las comidas principales, si hay alguna opción para la IA.
    Por turnos (1.er ingrediente de cada plato, luego el 2.º...) para cubrir todos los platos.
    Siempre los mismos y en el mismo orden, para poder repetir la comparación."""
    por_plato = [
        [(plato, i.alimento) for i in plato.ingredientes
         if opciones(plato, i.alimento, {i.alimento}, catalogo)]
        for plato in catalogo.platos if plato.momento is not Momento.EXTRA
    ]
    por_turnos = [caso for turno in zip_longest(*por_plato) for caso in turno if caso is not None]
    return por_turnos[:MAX_CASOS]


def main():
    con_ia = "--sin-ia" not in sys.argv
    catalogo = cargar_catalogo()
    sustitutos = cargar_sustitutos()
    nombre = {a.id: a.nombre for a in catalogo.alimentos}
    filas = []
    for plato, rechazado in casos(catalogo):
        adaptado = adaptar_plato(plato, {rechazado}, catalogo, sustitutos)
        a = next((i.alimento for i in adaptado.ingredientes if i.alimento not in {x.alimento for x in plato.ingredientes}),
                 None) if adaptado else None
        b, segundos, valido, intentos = None, None, None, None
        if con_ia:
            inicio = time.perf_counter()
            try:
                b, llamada = elegir_sustituto(plato, rechazado, {rechazado}, catalogo)
                valido, intentos = llamada.valido, llamada.intentos
            except ErrorIA as error:
                print(f"   IA no disponible: {error}")
                valido = False
            segundos = round(time.perf_counter() - inicio, 2)
        fila = {
            "plato": plato.nombre,
            "quitado": nombre[rechazado],
            "reglas_A": nombre.get(a, "— (se descarta el plato)"),
            "ia_B": nombre.get(b, "—") if con_ia else "",
            "ia_valida": valido, "ia_intentos": intentos, "ia_segundos": segundos,
            "version_prompt": VERSION_PROMPT if con_ia else "",
            "te_vale_A": "", "te_vale_B": "",
        }
        filas.append(fila)
        print(f"{fila['plato'][:40]:40} | sin {fila['quitado'][:22]:22} | A: {fila['reglas_A'][:28]:28} | B: {fila['ia_B']}")
    with open(ARCHIVO, "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel lee bien las tildes
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    sin_regla = sum(f["reglas_A"].startswith("—") for f in filas)
    print(f"\n{len(filas)} casos. Las reglas descartan el plato en {sin_regla}.")
    if con_ia:
        print(f"IA: {sum(bool(f['ia_valida']) for f in filas)} respuestas válidas de {len(filas)}.")
    print(f"Resultado en {ARCHIVO}: rellena te_vale_A y te_vale_B.")


if __name__ == "__main__":
    main()
