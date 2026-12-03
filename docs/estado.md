# Estado del proyecto

_Última actualización: 2026-12-03_

## 👉 Dónde estamos
**v0.1: el PASO 4 está terminado.** El formulario envía la semana y la página muestra los objetivos de cada día (todavía sin IA). Lo siguiente es el **paso 5** (modelo Pydantic del plan de la IA).

## Hecho
- **Paso 0:** repositorio git y GitHub, `.venv`, `requirements.txt` con versiones fijadas, `.gitignore`, `.env.example`, `README.md` y la ruta `GET /`.
- **Paso 1:** `app/modelos.py`
  - `TipoActividad`: `partido`, `entreno_fuerte`, `entreno_suave`, `descanso`.
  - `Dia`: `actividad` + `hora` (obligatoria con actividad, prohibida en descanso, con un `model_validator`).
  - `Semana`: `dias` (exactamente 7; la posición 0 es el lunes) + `peso_kg` (de 30 a 200).
- **Paso 2:** `app/calendario.py`
  - `TipoDia`: los 4 de `TipoActividad` + `dia_antes_partido`.
  - `clasificar_semana(semana) -> list[TipoDia]`. Prioridad: partido > día antes de partido > actividad. El día siguiente es `(i + 1) % 7`.
- **Investigación:** `docs/investigacion_nutricion.md` y `docs/investigacion_notas/`. Solo los hidratos cambian según el día; no se estiman calorías; la app nunca fija un objetivo de peso.
- **Paso 3:** `app/reglas.py`
  - `Rango` (`minimo`, `maximo`, con `maximo >= minimo`).
  - `ObjetivoDiaGporKg` (la regla) con `calcular_gramos(peso_kg, tipo_dia) -> ObjetivoDiaGramos` (crea un objeto nuevo; la grasa se copia con `model_copy()`).
  - `REGLAS_POR_DIA`: `TipoDia → ObjetivoDiaGporKg`, con fuentes y "PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA".
- **Paso 4:** plantillas `base.html`, `formulario.html` (7 días + peso) y `resultados.html` (Claude); ruta `POST /plan` en `app/main.py` (usuario): `request.form()` → 7 `Dia` (hora vacía → `None` con `or None`) → `Semana` → `clasificar_semana` → `REGLAS_POR_DIA[tipo].calcular_gramos(...)` → `resultados.html`.
- **Tests: 43 pasando** (modelos 17, calendario 6, reglas 14, rutas 6).

## Siguiente: paso 5, modelo del plan de la IA (juntos)
Diseñar con Pydantic cómo es el plan que devolverá la IA (días → comidas → alimentos/cantidades) y validarlo con un JSON de ejemplo escrito a mano. Aquí se decide lo de `extra="forbid"`.

## Pasos que quedan en v0.1
| # | Paso | Quién |
|---|---|---|
| 5 | Modelo Pydantic del plan (la salida de la IA), validado con un JSON de ejemplo | juntos |
| 6 | `app/ia.py`: prompt + `client.messages.parse(output_format=...)` + un reintento si la validación falla (tests con mock) | Claude, explicándolo |
| 6b | Gustos por rechazo: modelo de los rechazados (p. ej. `list[str]`), campos ocultos, ruta para regenerar y su hueco en el prompt | juntos |
| 7 | `app/planificador.py` (calendario → reglas → IA) + `plan.html` con el plan, el motivo de cada ajuste y el aviso visible. Aquí se comprueba la grasa (% de la energía del menú) | usuario el planificador, Claude el HTML |
| 8 | Límites de seguridad: alergias o condiciones médicas → recomendar acudir a un profesional | juntos |

## Pendientes pequeños
- **Errores de validación en `POST /plan` → error 500:** un peso fuera de 30–200 o un partido/entreno sin hora lanzan `ValidationError` y nadie lo captura. Mostrar un mensaje claro en el formulario (se puede tratar en el paso 8 o antes).
- **`extra="forbid"`** (`model_config = ConfigDict(extra="forbid")`): decidir si se usa en las reglas y en el modelo del plan de la IA (paso 5). Apuntarlo en `decisiones.md`.
- Un comentario en `Rango` que explique por qué se acepta 6–6 (usuario).
- Un porcentaje > 100 (`Rango(minimo=20, maximo=150)`) hoy se acepta.
- `app/modelos.py:28`: rellenar `# Límites del peso: mínimo ___ porque ___` y aplicar PEP 8 (usuario).

## Lecciones aprendidas
- **Revisión del paso 4 (2026-12-03):** el fallo puesto se escapó: un test buscaba `"372–496"` con `in`, pero ese rango sale también en el día de partido, así que pasaba aunque el lunes se clasificara mal. Se arregló con `.count(...) == 2`. No aceptar un test que no se entiende.
- **Revisiones:** "todo ok" no basta; responder siempre las 4 preguntas. Para cada test, preguntarse qué cambio del código lo haría fallar (un test que no puede fallar no sirve).
- `=` con objetos no copia: pone otra etiqueta al mismo objeto. Para copiar un modelo de Pydantic, `model_copy()`.
- Pydantic valida al **crear** el objeto, no al cambiar un campo después: mejor crear objetos nuevos.
- Pydantic ignora por defecto los campos de más (`extra="ignore"`).
- Comparar decimales en los tests con `pytest.approx`.

## Problemas / notas
- **Guardar antes de probar:** un ● en la pestaña de VS Code significa cambios sin guardar.
- **Usar el `.venv`:** con el Python del sistema no está `pytest`.
- **Arrancar uvicorn** en el terminal de VS Code con el `.venv` activo (`.venv\Scripts\activate`), no con `!` (bloquea la sesión). Si algo falla al pulsar un botón, el error completo sale en ese terminal: leer la última línea.
- **Imports:** dentro de `app/` se importa siempre con `app.`. Todo se ejecuta desde la raíz (`pytest`, `uvicorn app.main:app --reload`), nunca con el botón ▶ del editor.
- En la consola de Windows las tildes salen como `D�a`; el archivo está bien.
- `git commit` está bloqueado para Claude: los commits los hace el usuario con `!`.
- Conocido: si este lunes hay partido y el de la semana siguiente no, el domingo se clasifica mal (se revisará en v0.5).
- Python 3.14.5.
- El antiguo plan de estudio del vuelo se borró; está en git: `git show 8c6eaff:docs/estudio_vuelo.md`.
