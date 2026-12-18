# Estado del proyecto

_Última actualización: 2026-12-18_

## 👉 Dónde estamos
**v0.1, casi terminada** (2026-12-17). **La web ya monta el plan con el catálogo, sin IA** (paso 4), con horas según las sesiones (3a.2), cambio de ingredientes con reglas (5A) y calculadora de pesaje (7b). **617 tests en verde.** Falta: comprobar los códigos de CIQUAL y ampliar a 30 platos (3b), y la IA para cambiar ingredientes comparada con las reglas (5B).

- **Probado en el navegador por Claude (2026-12-18, con Claude in Chrome):** semana de 72 kg con 7 sesiones y partido el sábado a las 12:00 → los 7 días cumplen sus objetivos; el sábado, desayuno 3 h 30 min antes y comida 20 min después del partido. Quitar avena y merluza → copos de maíz y pollo, y las casillas "ya quitados" salen marcadas. `/pesaje` (72 → 70,6 kg, 0,8 L, 100 min) → 2,2 L de sudor, 1,3 L/h, reponer 1,8–2,1 L. Un peso absurdo da 422 con su mensaje; un "sí" del filtro (también repetido con un "no") lleva a la página del profesional en las dos rutas.
- **⚠️ Sin commit (2026-12-17, sesión autónoma mientras el usuario entrenaba):** todo lo de los pasos 3a.2, 4, 5A y 7b está en el árbol de trabajo. Cada paso pasó `/code-review` y se corrigió lo que encontró (ver la tabla de commits sugeridos abajo). El usuario lo revisa y hace los commits.

- **Subido a GitHub** (2026-12-17): commit `f6b3e66` con los pasos 1 y 2 del catálogo y la revisión, más los pasos 6 y 7.
- **Revisión de arquitectura hecha:** `docs/revision_arquitectura.md`. La base es buena; son propuestas pendientes de que el usuario decida.
- **Metodología:** hasta terminar v0.1, Claude escribe todo el código y los fallos puestos a propósito están en pausa (`CLAUDE.md`). Desde el 2026-12-17, `/code-review` antes de cada commit.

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
- **Paso 7** (2026-12-11): `app/planificador.py`, ruta `POST /plan/comidas`, `plan.html` y `_macros.html`. Probado por el usuario.
- **Catálogo, paso 1** (2026-12-12): `app/catalogo.py` y `app/datos/` (34 alimentos de CIQUAL, 10 platos y 3 extras). Al usuario le valen los platos. La avena no le gusta: se trata como alimento rechazado, no se borra.
- **Catálogo, paso 3a.1** (2026-12-17): `montar_semana` en `app/montador.py` elige los platos de los 7 días: no repite plato dos días seguidos si hay alternativa, reparte los menos usados, prueba la siguiente combinación si una no cumple y lanza `DiaImposible` con el nombre del día. `ver_platos.py` enseña ya una semana. **374 tests en verde.**
- **Paso 4** (2026-12-17): la web monta el plan con el catálogo (`planificar` en `app/planificador.py` → `ResultadoPlan`). Lista cerrada de campos ocultos (`CAMPOS_SEMANA`), rechazados por id con casillas (un id desconocido da 422), "peso cocinado" en la web (campo `peso` en `alimentos.json`), motivos y avisos del horario, cita de CIQUAL y red de seguridad `PlanNoVerificado`.
- **Paso 5A** (2026-12-17): `app/sustitucion.py` y `app/datos/sustitutos.json`: un alimento quitado se cambia por su primer sustituto del mismo grupo, conservando el macro principal. Quitar la avena ya no quita platos.
- **Paso 7b** (2026-12-17): `app/pesaje.py` y `/pesaje`: sudor, % perdido, tasa por hora y litros a reponer, con validación de erratas.
- **Catálogo, paso 3a.2** (2026-12-17): `app/horario.py` con `colocar_horas(dia) -> Horario` (horas, extras, motivos y avisos). Comida previa 3–4 h antes del partido (V17), recuperación en ≤ 2 h tras partido o sesión fuerte (V18), franjas por comida, ≥ 2 h entre comidas y cena hasta las 23:45 tras un partido de noche (`decisiones.md`). `montar_dia` y `montar_semana` reciben el horario (sin él, el habitual). Los motivos aún no se muestran: se conectan en el paso 4.
- **Catálogo, paso 2** (2026-12-12): `app/montador.py` ajusta las raciones al objetivo y al peso y añade hasta 2 extras. Se ven con `python -m scripts.ver_platos 70 avena`. Sin avena, de 45 a 90 kg sale cualquier combinación en cualquier tipo de día; en carga muy alta falla la mayoría a 95 kg y todas a 100 kg.

## Siguiente
**Decidido (2026-12-17):** se conecta la web con los 10 platos antes de ampliar a 30, y el cambio de ingredientes se hace primero con reglas y la IA encima después, comparándolas (punto 18 de `revision_arquitectura.md`).

Orden recomendado para terminar v0.1:
| # | Paso |
|---|---|
| 0 | **Usuario:** hacer los commits (la prueba en el navegador ya la hizo Claude el 2026-12-18). Falta probar a mano un partido de noche y recuperar un alimento quitado |
| 3b | Comprobar uno a uno los códigos de CIQUAL (el repositorio oficial, `entrepot.recherche.data.gouv.fr`, doi:10.57745/RDMHWY, estaba en mantenimiento el 2026-12-17). Después, ampliar a unos 30 platos y sus sustitutos |
| 5B | **Código hecho y probado con un modelo falso (`app/ia_sustitucion.py`), sin conectar a la web.** Falta: ejecutar `python -m scripts.comparar_sustituciones` con la clave (~25 llamadas), rellenar "te_vale" en el CSV y decidir si la IA se queda. Los tokens no se registran todavía (`ModeloGemini` solo devuelve el texto). Decidir entonces qué se queda de `ia.py` (`generar_plan` ya no lo usa la web) |
| — | Mostrar al jugador los sustitutos posibles para que elija él (hoy se usa el primero automáticamente) |

### Commits sugeridos (2026-12-17)
| Commit | Archivos |
|---|---|
| Paso 3a.2: horas de las comidas según las sesiones | `app/horario.py`, `tests/test_horario.py`, `app/montador.py`, `tests/test_montador.py` |
| Paso 4: la web monta el plan con el catálogo | `app/planificador.py`, `app/main.py`, `app/formulario.py`, `app/catalogo.py`, `app/datos/alimentos.json`, plantillas `plan.html`, `_macros.html`, `resultados.html`, `base.html`, tests `test_planificador.py`, `test_rutas_plan.py`, `test_catalogo.py` |
| Paso 5A: cambio de ingredientes con reglas | `app/sustitucion.py`, `app/datos/sustitutos.json`, `tests/test_sustitucion.py`, `scripts/ver_platos.py` |
| Paso 5B: sustitución con IA preparada (sin conectar) | `app/ia_sustitucion.py`, `app/ia.py` (esquema opcional), `tests/ayudas.py`, `tests/test_ia_sustitucion.py`, `scripts/comparar_sustituciones.py`, `.gitignore` |
| Filtro: campos repetidos | `app/filtro.py`, `tests/test_filtro.py` (y un test en `tests/test_rutas_plan.py`) |
| Paso 7b: calculadora de pesaje (con filtro) | `app/pesaje.py`, `app/templates/pesaje.html`, `formulario.html`, `_macros.html`, `profesional.html`, `tests/test_pesaje.py`, `tests/test_rutas_pesaje.py` |
| Docs | `CLAUDE.md` (`/code-review` antes de cada commit), `docs/decisiones.md`, `docs/estado.md`, `docs/dossier_pendiente.md` |

Varios archivos (`main.py`, `montador.py`, `test_montador.py`) tienen cambios de más de un paso: lo más sencillo es un solo commit, o usar `git add -p` para separarlos.

## Pendientes pequeños
- **Nombre del plato tras un cambio (visto en el navegador, 2026-12-18):** si el nombre con "(cambio: …)" pasa de 80 caracteres, sale "Merluza con patatas al horno, ensalada y yogur (con cambios)" aunque ya lleve pollo. Confunde. Idea: usar un nombre corto del sustituto o quitar del nombre el alimento cambiado.
- **Revisar (usuario), seguridad:** la calculadora de pesaje **ahora pasa por el filtro**, aunque no genera plan (invita a pesarse y da litros: no es para un menor, un TCA o una enfermedad renal). Es la opción prudente. Si prefieres quitarlo, es la V40 de `docs/dossier_pendiente.md`.
- **Dossier:** `docs/dossier_pendiente.md` tiene las decisiones nuevas para el dietista (V28–V40). Revisarlo y pasarlo al dossier de Claude Docs.
- **Decidir (usuario):** con las reglas del 3a.2, una comida principal puede caer justo antes de un entreno (p. ej., comida a las 13:15 con pista a las 13:30), porque la comida previa solo se exige antes del partido. ¿Se aplica también a los entrenos el mínimo de 1 h de ACSM?
- **Constante `VERSION_MOTOR`** en `app/reglas.py` (decisión del 2026-12-04).
- Un comentario en `Rango` que explique por qué se acepta 6–6 (usuario).
- Un porcentaje > 100 (`Rango(minimo=20, maximo=150)`) hoy se acepta.
- `app/modelos.py:74`: rellenar `# Límites del peso: mínimo ___ porque ___` y aplicar PEP 8 (usuario).

## Acciones fuera del código
- **Pregunta para el dietista (2026-12-12):** a 70 kg, pasar de 120 a 121 min de entreno fuerte sube los hidratos de 420 a 595 g (centro del rango). ¿Conviene una transición gradual? **Añadida al dossier** (2026-12-17): pregunta en las dudas abiertas de la sección 3 y fila **V27** en la hoja de validación. **Falta añadir al dossier** que revise los platos, las raciones y los mínimos de proteína del catálogo.
- **Antes del piloto:** aclarar si las condiciones de Gemini permiten esta app ("not for consumer use", menores de 18 años) y usar la capa de pago.
- **Pregunta para el dietista (2026-12-08):** ¿un objetivo opcional (ganar masa, mantener o perder peso), con qué datos (altura, composición corporal) y con qué límites? Hoy no se hace: la app no fija objetivos de peso (`CLAUDE.md`) y las guías usan g/kg del peso real, que ya refleja la altura. **Añadida al dossier** (2026-12-08): pregunta en las dudas abiertas de la sección 8 y fila **V26** en la hoja de validación (ahora 26 decisiones).
- **Dietista-nutricionista:** enviarle el dossier de validación, que está en Claude Docs: https://claude.ai/artifact/WpsV2tKhqqXL5wRzRxC7pr. Tiene 14 secciones y una hoja de validación con 27 decisiones (Sí / Cambiar / No). Cuando responda, pasar sus veredictos al código y a `decisiones.md`.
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
- **Limitación de la web actual:** los macros de cada alimento los estima la IA; la verificación solo comprueba que las sumas cumplen los objetivos. Se resuelve al conectar el catálogo (paso 4).
- **Gemini, capa gratuita:** sufre saturación (503) y la cuota diaria es baja y cambia sin aviso (un 429 = cuota agotada). Para usuarios del EEE las condiciones exigen la capa de pago (`revision_arquitectura.md`).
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
