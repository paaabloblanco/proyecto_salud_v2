# Estado del proyecto

_Última actualización: 2026-12-07_

## 👉 Dónde estamos
**v0.1: hechos los pasos 4c, 5, 5b y 6.** `app/ia.py` funciona con un modelo falso en los tests, pero **todavía no ha devuelto ningún plan con Gemini de verdad**. Lo siguiente es que el usuario ejecute `python -m scripts.probar_ia` (ver "Siguiente").

**Cambio de metodología (2026-12-07):** hasta terminar v0.1, Claude escribe todo el código y los fallos puestos a propósito están en pausa (`CLAUDE.md` y `decisiones.md`).

## Hecho
- **Paso 0:** repositorio git y GitHub, `.venv`, `requirements.txt` con versiones fijadas, `.gitignore`, `.env.example`, `README.md` y la ruta `GET /`.
- **Paso 1:** `app/modelos.py` (sustituido en el paso 4b)
  - `TipoActividad`: `partido`, `entreno_fuerte`, `entreno_suave`, `descanso`.
  - `Dia`: `actividad` + `hora` (obligatoria con actividad, prohibida en descanso, con un `model_validator`).
  - `Semana`: `dias` (exactamente 7; la posición 0 es el lunes) + `peso_kg` (de 30 a 200).
- **Paso 2:** `app/calendario.py` (reescrito en el paso 4b)
  - `TipoDia`: los 4 de `TipoActividad` + `dia_antes_partido`.
  - `clasificar_semana(semana) -> list[TipoDia]`. Prioridad: partido > día antes de partido > actividad. El día siguiente es `(i + 1) % 7`.
- **Investigación:** `docs/investigacion_nutricion.md` y `docs/investigacion_notas/`. Solo los hidratos cambian según el día; no se estiman calorías; la app nunca fija un objetivo de peso.
- **Paso 3:** `app/reglas.py`
  - `Rango` (`minimo`, `maximo`, con `maximo >= minimo`).
  - `ObjetivoDiaGporKg` (la regla) con `calcular_gramos(peso_kg, tipo_dia) -> ObjetivoDiaGramos` (crea un objeto nuevo; la grasa se copia con `model_copy()`).
  - `REGLAS_POR_DIA`: `TipoDia → ObjetivoDiaGporKg`, con fuentes y "PENDIENTE DE VALIDAR POR UN DIETISTA-NUTRICIONISTA".
- **Paso 4:** plantillas `base.html`, `formulario.html` (7 días + peso) y `resultados.html` (Claude); ruta `POST /plan` en `app/main.py` (usuario): `request.form()` → 7 `Dia` (hora vacía → `None` con `or None`) → `Semana` → `clasificar_semana` → `REGLAS_POR_DIA[tipo].calcular_gramos(...)` → `resultados.html`.
- **Paso 4b** (Claude lo escribió todo, a petición del usuario):
  - `app/modelos.py`: `TipoSesion`, `Intensidad`, `Sesion` (intensidad **o** RPE, exactamente uno; `nivel()` convierte el RPE), `Dia(sesiones: list[Sesion])` con 0–3 sesiones que no se solapen (`minuto_del_dia`). `TipoActividad` ya no existe.
  - `app/calendario.py`: `TipoDia` con 7 tipos, `hay_partido(dia)`, `carga_del_dia(dia)` y `clasificar_semana`.
  - `app/reglas.py`: bandas muy alta 7–10, alta 5–7, media 4–6 y baja 3–5 g/kg (provisionales, V22–V25).
  - `app/main.py`: `leer_semana(formulario)` con los campos `<campo>_<día>_<sesión>`. Formulario con 3 huecos por día; los resultados muestran las sesiones.
  - `tests/ayudas.py`: `sesion(...)`, la ayuda común de los tests. Los tests de `leer_semana` comprueban que ninguna sesión mal rellenada pasa.
- **Paso 4c** (Claude): `app/hidratacion.py` con `hidratacion_sesion` y `hidratacion_dia` (antes 5–7 mL/kg entre 4 y 2 h antes, durante con el 2 % del peso en kg y después) y `BASE_DIARIA`. Se muestra en `resultados.html`.
- **Paso 5** (Claude): `app/plan.py` (`PlanSemana` → `DiaPlan` → `Comida` → `Alimento`, todo con `extra="forbid"`, y `Macros` con `kcal()`, `porcentaje_grasa()` y `+`) y `app/verificacion.py` (`problemas_dia`, `problemas_plan`). Ejemplo escrito a mano: `tests/datos/dia_plan_ejemplo.json`. En v0.1 la IA estima los macros de cada alimento.
- **Paso 5b** (Claude): `app/filtro.py` (`evaluar_filtro` → PASA / BLOQUEADO / INCOMPLETO, falla cerrado), `app/formulario.py` (`datos_semana`, `leer_semana`, `mensajes_de_error`) y las plantillas `formulario.html` (preguntas, errores y datos ya escritos) y `profesional.html`. Se acabó el error 500.
- **Paso 6** (Claude): `app/config.py` (`.env` con `pydantic-settings`, `SecretStr`), `app/ia.py` (`generar_plan`, `revisar_respuesta`, `construir_mensaje`, `ModeloGemini`, `ErrorIA`) y `scripts/probar_ia.py` (prueba manual con la clave). `google-genai==3.7.0` sustituye a `anthropic`.
- **Ajustes de Gemini tras la primera prueba real** (`decisiones.md`, 2026-12-07): esquema simplificado para Google (`esquema_para_ia()`), `thinking_level=LOW`, tiempo de espera de 240 s, reintentos automáticos de la librería para 500 y 503, mensajes de error según el caso y AFC desactivado.
- **Tests: 244 pasando.**

## Siguiente
1. **Probar la IA de verdad** (usuario): `python -m scripts.probar_ia` con el `.venv` activo. El `.env` ya está en la raíz con `MODELO_IA=gemini-3.5-flash-lite`.
   - Historial de la primera prueba (2026-12-07): **504** (tardaba más de 120 s; arreglado con razonamiento bajo y 240 s) → **503** con `gemini-3.8-flash` (saturado; los reintentos funcionaron, pero seguía saturado) → **400 "too many states"** con `gemini-3.5-flash-lite` (esquema demasiado complejo; arreglado con el esquema simplificado). **El arreglo del 400 todavía no se ha probado.**
   - Si sale el plan: revisar como jugador si los alimentos, las cantidades y las horas tienen sentido con las sesiones.
   - Si sale `WARNING: Plan rechazado` y luego el plan: normal, ha hecho falta el reintento.
   - Si salen los dos intentos rechazados: mirar los problemas del WARNING (¿se queda corto de hidratos?) y ajustar las instrucciones del prompt.
   - Si vuelve un 503: probar más tarde o volver a `gemini-3.8-flash`. Si sale un 429: se ha agotado la cuota del día, que se reinicia a las 9:00 en España.
2. **Probar la web** (usuario): el filtro, los objetivos, la hidratación y los mensajes de error.
3. **Paso 7** (Claude): `app/planificador.py` y `plan.html`. Para mostrar el plan en la web hay que llamar a la IA desde la ruta (es lenta: unos segundos o más) y mostrar `ErrorIA` como mensaje.

## Pasos que quedan en v0.1
| # | Paso | Quién |
|---|---|---|
| 6b | Gustos por rechazo: modelo de los rechazados (p. ej. `list[str]`), campos ocultos, ruta para regenerar y su hueco en el prompt | Claude |
| 7 | `app/planificador.py` (calendario → reglas → IA) + `plan.html` con el plan, el motivo de cada ajuste y el aviso visible. La verificación ya existe (`verificacion.py`): aquí se usa | Claude |
| 7b | Calculadora de pesaje (página aparte): `peso_antes_kg`, `peso_despues_kg` y `bebido_l` → sudor perdido, % del peso perdido y litros a reponer (× 1,25–1,5). Con validación de entradas raras | Claude |

## Pendientes pequeños
- **Constante `VERSION_MOTOR`** en `app/reglas.py` (decisión del 2026-12-04).
- Un comentario en `Rango` que explique por qué se acepta 6–6 (usuario).
- Un porcentaje > 100 (`Rango(minimo=20, maximo=150)`) hoy se acepta.
- `app/modelos.py:74`: rellenar `# Límites del peso: mínimo ___ porque ___` y aplicar PEP 8 (usuario).

## Acciones fuera del código
- **Dietista-nutricionista:** enviarle el dossier de validación, que está en Claude Docs: https://claude.ai/artifact/WpsV2tKhqqXL5wRzRxC7pr. Tiene 14 secciones y una hoja de validación con 25 decisiones (Sí / Cambiar / No). Cuando responda, pasar sus veredictos al código y a `decisiones.md`.
- **Preparador físico:** generar con otra IA la explicación y las maquetas de la app (el prompt está en la conversación del 2026-12-04) y pedirle su opinión sincera.

## Lecciones aprendidas
- **Revisión de `Sesion` (2026-12-04):** antes de pedir un cambio, buscar si un test ya cubre ese caso (el "validador para el tipo" ya lo hacía el `StrEnum`). Ignorar en silencio datos que se contradicen (intensidad + RPE) es peligroso: mejor rechazarlos.
- **Un test tiene que poder fallar:** se comprueba rompiendo el código a propósito y viendo que el test se pone en rojo (así se vio que un empate 4–6/4–6 no lo detectaba el test de las bandas).
- **Un validador nuevo puede romper los datos de prueba:** el de los solapes tumbó 3 tests cuyas sesiones de ejemplo se pisaban. Eso es bueno: el validador funciona.
- **Revisión del paso 4 (2026-12-03):** el fallo puesto se escapó: un test buscaba `"372–496"` con `in`, pero ese rango sale también en el día de partido, así que pasaba aunque el lunes se clasificara mal. Se arregló con `.count(...) == 2`. No aceptar un test que no se entiende.
- **Revisiones:** "todo ok" no basta; responder siempre las 4 preguntas. Para cada test, preguntarse qué cambio del código lo haría fallar (un test que no puede fallar no sirve).
- `=` con objetos no copia: pone otra etiqueta al mismo objeto. Para copiar un modelo de Pydantic, `model_copy()`.
- Pydantic valida al **crear** el objeto, no al cambiar un campo después: mejor crear objetos nuevos.
- Pydantic ignora por defecto los campos de más (`extra="ignore"`).
- Comparar decimales en los tests con `pytest.approx`.

## Problemas / notas
- **Gemini, capa gratuita:** sufre saturación (503) y la cuota diaria es baja y cambia sin aviso. Además, Google puede usar los datos enviados para mejorar sus productos: antes del piloto (v0.5) habrá que pasar a la capa de pago (`decisiones.md`).
- La clave está en `.env` (raíz del proyecto), nunca en otro sitio. El error real de Google sale en el terminal (`ERROR:app.ia:…`); al jugador le llega un mensaje sencillo.
- **Guardar antes de probar:** un ● en la pestaña de VS Code significa cambios sin guardar.
- **Usar el `.venv`:** con el Python del sistema no está `pytest`.
- **Arrancar uvicorn** en el terminal de VS Code con el `.venv` activo (`.venv\Scripts\activate`), no con `!` (bloquea la sesión). Si algo falla al pulsar un botón, el error completo sale en ese terminal: leer la última línea.
- **Imports:** dentro de `app/` se importa siempre con `app.`. Todo se ejecuta desde la raíz (`pytest`, `uvicorn app.main:app --reload`), nunca con el botón ▶ del editor.
- En la consola de Windows las tildes salen como `D�a`; el archivo está bien.
- `git commit` está bloqueado para Claude: los commits los hace el usuario con `!`.
- Conocido: si este lunes hay partido y el de la semana siguiente no, el domingo se clasifica mal (se revisará en v0.4, con el calendario de fechas reales).
- Python 3.14.5.
- El antiguo plan de estudio del vuelo se borró; está en git: `git show 8c6eaff:docs/estudio_vuelo.md`.
