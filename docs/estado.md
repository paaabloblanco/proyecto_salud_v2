# Estado del proyecto

_Última actualización: 2026-12-04_

## 👉 Dónde estamos
**v0.1: el PASO 4 está terminado.** El formulario envía la semana y la página muestra los objetivos de cada día (todavía sin IA). Lo siguiente es el **paso 4b** (calendario con sesiones), antes del paso 5.

**Cambio de visión (2026-12-04):** el proyecto pasa a ser un producto real, para jugadores de amateurs a profesionales. Hay hoja de ruta nueva en `CLAUDE.md` y los porqués en `decisiones.md`. El filtro de seguridad se adelanta al paso 5b.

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

## Siguiente: paso 4b, calendario con sesiones
Un día pasa de "una actividad" a "de 0 a 3 sesiones". Cada sesión: tipo (pista, gimnasio o partido), hora, duración e intensidad (3 niveles o RPE de 1 a 10; el RPE se convierte en 1–3 suave, 4–6 media y 7–10 fuerte). La clasificación da partido, día antes de partido, carga baja, media, alta o muy alta, o descanso. Las bandas de hidratos son provisionales y están en el dossier (V22–V25).
1. Modelos `Sesion` y `Dia` nuevos, con sus tests (juntos).
2. Clasificación y carga del día en `calendario.py` (usuario; Claude plantea el problema y da pistas).
3. Reglas con las bandas nuevas en `reglas.py` (usuario).
4. Formulario con hasta 3 sesiones por día y la ruta adaptada (Claude el HTML, usuario la ruta).
5. Adaptar los tests que se rompan.

## Paso 4c: hidratación por sesión (después del 4b)
Para cada sesión: **antes**, 5–7 mL/kg entre 4 y 2 h antes de la hora de inicio (UEFA 2021); **durante**, beber según la sed en cada cambio; **después**, reponer con agua y una comida con algo salado. Base diaria: "unos 2–2,5 L de agua total al día, contando la de los alimentos" (EFSA 2010). Función de reglas (usuario) + mostrarla en la página (Claude). Las cifras están pendientes del dietista (dossier, sección 10 y V19).

## Después: paso 5, modelo del plan de la IA (juntos)
Diseñar con Pydantic cómo es el plan que devolverá la IA (días → comidas → alimentos/cantidades) y validarlo con un JSON de ejemplo escrito a mano. Aquí se decide lo de `extra="forbid"`.

## Pasos que quedan en v0.1
| # | Paso | Quién |
|---|---|---|
| 5 | Modelo Pydantic del plan (la salida de la IA), validado con un JSON de ejemplo | juntos |
| 5b | Filtro de seguridad: 4 preguntas (menor de 18, alergias o intolerancias, condiciones médicas, TCA) → si alguna es "sí", no hay plan y se muestra la recomendación de acudir a un profesional. Aquí se arregla también el error 500 de validación | usuario la lógica, Claude el HTML |
| 6 | `app/ia.py`: prompt + `client.messages.parse(output_format=...)` + un reintento si la validación falla (tests con mock) | Claude, explicándolo |
| 6b | Gustos por rechazo: modelo de los rechazados (p. ej. `list[str]`), campos ocultos, ruta para regenerar y su hueco en el prompt | juntos |
| 7 | `app/planificador.py` (calendario → reglas → IA) + `plan.html` con el plan, el motivo de cada ajuste y el aviso visible. Aquí se comprueba la grasa (% de la energía del menú) | usuario el planificador, Claude el HTML |
| 7b | Calculadora de pesaje (página aparte): `peso_antes_kg`, `peso_despues_kg` y `bebido_l` → sudor perdido, % del peso perdido y litros a reponer (× 1,25–1,5). Con validación de entradas raras | usuario la lógica, Claude el HTML |

## Pendientes pequeños
- **Errores de validación en `POST /plan` → error 500:** un peso fuera de 30–200 o un partido/entreno sin hora lanzan `ValidationError` y nadie lo captura. Mostrar un mensaje claro en el formulario (paso 5b).
- **Constante `VERSION_MOTOR`** en `app/reglas.py` (decisión del 2026-12-04).
- **`extra="forbid"`** (`model_config = ConfigDict(extra="forbid")`): decidir si se usa en las reglas y en el modelo del plan de la IA (paso 5). Apuntarlo en `decisiones.md`.
- Un comentario en `Rango` que explique por qué se acepta 6–6 (usuario).
- Un porcentaje > 100 (`Rango(minimo=20, maximo=150)`) hoy se acepta.
- `app/modelos.py:28`: rellenar `# Límites del peso: mínimo ___ porque ___` y aplicar PEP 8 (usuario).

## Acciones fuera del código
- **Dietista-nutricionista:** enviarle el dossier de validación, que está en Claude Docs: https://claude.ai/artifact/WpsV2tKhqqXL5wRzRxC7pr. Tiene 14 secciones y una hoja de validación con 25 decisiones (Sí / Cambiar / No). Cuando responda, pasar sus veredictos al código y a `decisiones.md`.
- **Preparador físico:** generar con otra IA la explicación y las maquetas de la app (el prompt está en la conversación del 2026-12-04) y pedirle su opinión sincera.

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
- Conocido: si este lunes hay partido y el de la semana siguiente no, el domingo se clasifica mal (se revisará en v0.4, con el calendario de fechas reales).
- Python 3.14.5.
- El antiguo plan de estudio del vuelo se borró; está en git: `git show 8c6eaff:docs/estudio_vuelo.md`.
