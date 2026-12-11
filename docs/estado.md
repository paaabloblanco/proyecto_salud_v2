# Estado del proyecto

_Última actualización: 2026-12-11_

## 👉 Dónde estamos
**v0.1: hechos los pasos 4c, 5, 5b y 6. Gemini ya ha devuelto un plan real que pasa la verificación** (2026-12-07, `gemini-3.5-flash`, al 3.er intento). Los cambios de esta sesión (cifra objetivo, reintentos con cuánto falta, redondeos y 3 intentos) tienen los 267 tests en verde, pero **falta el commit** (lo hace el usuario): `Paso 6: cifra objetivo, reintentos con cuánto falta, redondeos que no engañan y 3 intentos`.

**2026-12-08:** hecho a) (bloque "Calidad del menú" en las instrucciones de la IA) y probado: ✅ plan válido al 3.er intento (7 → 1 → 0 problemas). Mejoró mucho: verdura en comida y cena, aceite solo en ensaladas y tostadas, proteína variada, menos pan (viernes ~220 g frente a ~430). Queda: la grasa del 1.er intento suele quedarse por debajo del 20 % porque la IA elige versiones desnatadas y magras ("comida de deportista"), y el desayuno se repite (avena, leche y plátano 5 días). Siempre hacen falta 3 llamadas: en la web, más espera.
**Segunda prueba del prompt (desnatados y desayunos):** desayunos variados y lácteos enteros ✅, pero sigue haciendo falta el 3.er intento: la grasa baja los días de **más hidratos** (partido, día antes y carga muy alta). No es un fallo de la IA: a 70 kg, con ~590 g de hidratos y 150 g de proteína, el 20 % de grasa exige ~82 g y ~3.700 kcal. Pregunta añadida al dossier (sección 6, dudas abiertas), también sobre si 7–10 g/kg (V9) es realista para una doble sesión. No se cambia ninguna cifra hasta que responda el dietista.

**2026-12-11: la carga del día se elige por horas** (`carga_del_dia`, `decisiones.md`): solo suaves → baja; alguna media → media (≤ 2 h) o alta (> 2 h); alguna fuerte → alta (≤ 2 h) o muy alta (> 2 h). Ya no basta una doble sesión corta para caer en muy alta (7–10 g/kg, ~3.700 kcal a 70 kg). Sin cifras nuevas. Dossier: pregunta sobre V9 reformulada y filas de las bandas actualizadas, aceptadas el mismo día. **Tests: 271 pasando. Falta el commit.**

**2026-12-11: paso 7 hecho en código** (`app/planificador.py`, ruta `POST /plan/comidas`, `plan.html`, `_macros.html`; `decisiones.md`). **291 tests en verde.** Falta probarlo en el navegador con la clave de Gemini (usuario) y el commit.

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
- **Cifra a la que apuntar y reintentos concretos** (`decisiones.md`, 2026-12-07): el mensaje lleva el centro de cada rango (`Rango.centro()`) y cada problema dice cuánto falta o sobra (`pista_ajuste` en `verificacion.py`).
- **Redondeos y 3 intentos** (`decisiones.md`, 2026-12-07): los textos redondean el valor hacia fuera y los límites hacia dentro (`valor_mostrado`, `limites_mostrados`); `MAX_INTENTOS = 3`.
- **Carga por horas** (2026-12-11): ver arriba.
- **Tests: 271 pasando.**

## Siguiente
0. **Commits** (usuario): primero el del paso 6 (`app/ia.py`, `app/verificacion.py`, sus tests y el prompt del 2026-12-08); después, `Carga del día por horas de entreno` (`app/calendario.py`, `tests/test_calendario.py`, los `motivo` de `app/reglas.py` y los docs). Como `reglas.py` y los docs tienen cambios de las dos cosas, se puede hacer un solo commit con las dos.
   - a) Mejorar el prompt: **hecho** (2026-12-08).
   - Historial de las pruebas con Gemini (2026-12-07):
     - 1.ª: 504 (tardaba > 120 s; razonamiento bajo y 240 s) → 503 con `gemini-3.8-flash` (saturado) → 400 "too many states" con `flash-lite` (esquema simplificado).
     - 2.ª (`flash-lite`): formato bien, pero los 2 intentos cortos de proteína (100–109 g de 112) e hidratos → cifra objetivo en el mensaje y reintentos con cuánto falta.
     - 3.ª (`gemini-3.5-flash`): 8 problemas → 1 (grasa ~19,6 % mostrada como "20 %") → redondeos que no engañan y 3 intentos.
     - 4.ª (`gemini-3.5-flash`): ✅ 4 → 1 → 0 problemas, plan válido. Horarios bien colocados respecto a las sesiones; macros del lunes razonables en una cuenta rápida (la proteína quizá algo infraestimada).
   - Si algún día fallan los 3 intentos: probar `thinking_level=MEDIUM`. Si sale un 503: probar más tarde. Si sale un 429: cuota del día agotada (se reinicia a las 9:00 en España).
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
- **Pregunta para el dietista (2026-12-08):** ¿un objetivo opcional (ganar masa, mantener o perder peso), con qué datos (altura, composición corporal) y con qué límites? Hoy no se hace: la app no fija objetivos de peso (`CLAUDE.md`) y las guías usan g/kg del peso real, que ya refleja la altura. **Añadida al dossier** (2026-12-08): pregunta en las dudas abiertas de la sección 8 y fila **V26** en la hoja de validación (ahora 26 decisiones).
- **Dietista-nutricionista:** enviarle el dossier de validación, que está en Claude Docs: https://claude.ai/artifact/WpsV2tKhqqXL5wRzRxC7pr. Tiene 14 secciones y una hoja de validación con 26 decisiones (Sí / Cambiar / No). Cuando responda, pasar sus veredictos al código y a `decisiones.md`.
- **Preparador físico:** generar con otra IA la explicación y las maquetas de la app (el prompt está en la conversación del 2026-12-04) y pedirle su opinión sincera.

## Lecciones aprendidas
- **Con IA, una corrección concreta corrige mejor (2026-12-07):** con solo un rango, la IA se queda en el borde; con una cifra objetivo y "faltan 12 g" converge (8 → 1 → 0 problemas). Un fallo **sistemático** (siempre por debajo) indica la causa; uno aleatorio, no.
- **Redondear para mostrar puede cambiar la conclusión:** 19,6 % mostrado como "20 %; debe estar entre 20 y 35". Cerca de un límite se redondea hacia fuera (el valor) o hacia dentro (el límite). Y `round(x, 6)` antes de `floor`/`ceil` por los decimales binarios.
- **Optimizar para pasar un control no es hacerlo bien:** la IA añadió aceite a un desayuno de avena con leche para cuadrar la grasa.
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
- **Limitación conocida de v0.1:** los macros de cada alimento los estima la IA. La verificación comprueba que las sumas cumplen los objetivos, no que "150 g de pollo = 35 g de proteína" sea verdad. Se resuelve en v0.3 (macros de la BEDCA calculados en código).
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
