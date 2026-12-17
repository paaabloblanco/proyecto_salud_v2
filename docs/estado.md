# Estado del proyecto

_Última actualización: 2026-12-17_

## 👉 Dónde estamos
**v0.1, a mitad del cambio al catálogo de platos** (2026-12-12). Los menús de la IA no convencían (combinaciones raras), así que ahora el código monta los menús con platos revisados y macros de CIQUAL. Pasos 1, 2 y 3a.1 hechos. **La web todavía usa la IA** (paso 7, commit `3078617`). **374 tests en verde.**

- **Subido a GitHub** (2026-12-17): commit `f6b3e66` con los pasos 1 y 2 del catálogo y la revisión, más los pasos 6 y 7.
- **Revisión de arquitectura hecha:** `docs/revision_arquitectura.md`. La base es buena; son propuestas pendientes de que el usuario decida.
- **Metodología:** hasta terminar v0.1, Claude escribe todo el código y los fallos puestos a propósito están en pausa (`CLAUDE.md`).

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
- **Catálogo, paso 2** (2026-12-12): `app/montador.py` ajusta las raciones al objetivo y al peso y añade hasta 2 extras. Se ven con `python -m scripts.ver_platos 70 avena`. Sin avena, de 45 a 90 kg sale cualquier combinación en cualquier tipo de día; en carga muy alta falla la mayoría a 95 kg y todas a 100 kg.

## Siguiente
**Decidido (2026-12-17):** se conecta la web con los 10 platos antes de ampliar a 30, y el cambio de ingredientes se hace primero con reglas y la IA encima después, comparándolas (punto 18 de `revision_arquitectura.md`).

Orden recomendado para terminar v0.1:
| # | Paso |
|---|---|
| 3a.2 | Poner las horas de las comidas según las sesiones (hoy son fijas). Antes, decidir con el usuario cómo aplicar V17 (comida 3–4 h antes) y V18 (recuperación en ≤ 2 h) sin desayunos a las 7:00 |
| 4 | Conectar el catálogo a la web en lugar de la IA, con mensaje claro si sale `DiaImposible` y lista cerrada de campos ocultos. Los rechazados que llegan del navegador se comprueban contra los ids del catálogo (hoy `montar_semana` ignora en silencio un id que no existe). Cada alimento dice si es cocido o da el peso en crudo. Quitar de `ia.py` lo que sobre |
| 3b | Antes, comprobar uno a uno los códigos de CIQUAL. Después, ampliar a unos 30 platos |
| 5 | Cambiar ingredientes que no gustan: primero con reglas (lista cerrada) y después con la IA eligiendo IDs que comprueba el código. Comparar las dos con 20–30 casos y registrar cada llamada a la IA (modelo, prompt, tiempo, tokens y validación). Sustituye al 6b |
| 7b | Calculadora de pesaje (página aparte): `peso_antes_kg`, `peso_despues_kg` y `bebido_l` → sudor perdido, % del peso perdido y litros a reponer (× 1,25–1,5). Con validación de entradas raras |

## Pendientes pequeños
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
