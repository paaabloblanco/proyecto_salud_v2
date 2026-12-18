# Planificador de comidas para jugadores de futsal

## Qué es
App web que genera un plan semanal de comidas para jugadores de futsal según su calendario de entrenos y partidos y sus gustos.

**Público:** jugadores de futsal adultos, desde amateurs hasta profesionales. La idea es dar el máximo valor de forma barata, con prioridad en quienes no pueden pagar un nutricionista. Más adelante, posible versión para equipos.

**Objetivo:** construir un producto real y profesional, que también me sirva a mí como jugador profesional. Aprender (Python, APIs, IA, cloud) es el medio. Lo que la hace profesional son las reglas validadas por un dietista-nutricionista, los cálculos en código con tests y las pruebas con usuarios reales, no el número de tecnologías. Primero será una app web; la versión móvil vendrá más adelante.

## Regla principal de arquitectura: la IA propone y el código verifica
1. **Calendario** → cada día tiene de 0 a 3 sesiones (pista, gimnasio o partido) y se clasifica: partido, día antes de partido, carga baja, media, alta o muy alta según sus sesiones, o descanso.
2. **Motor de reglas** (Python) → cada tipo de día tiene sus objetivos nutricionales y horarios.
3. **Catálogo** (Python) → el código elige platos revisados, calcula sus macros con tablas oficiales (CIQUAL) y ajusta las raciones.
4. **Código** → comprueba que el plan cumple los objetivos. Nunca se muestra un plan que no los cumple.
5. **IA** → solo adapta platos: propone cambiar un ingrediente que no gusta por otro de una lista cerrada. El código lo comprueba y recalcula.

Estado del cambio (2026-12-12): la web aún genera los menús con la IA, hasta conectar el catálogo (`docs/estado.md`).

La IA nunca decide los objetivos nutricionales ni calcula los nutrientes. Eso lo hace siempre el código.

## Stack
- Backend: Python 3.11+ con FastAPI
- Frontend (v0): HTML con plantillas Jinja2 y el mínimo JavaScript posible
- IA: API de Gemini (Google), con la respuesta JSON validada con Pydantic
- Tests: pytest
- Base de datos y login (v0.2): Supabase (Postgres) u otra opción equivalente, a decidir al empezar v0.2
- La IA está detrás de un módulo propio (`app/ia.py`), para poder cambiar de proveedor sin tocar el resto
- Se valorarán más adelante, cuando el producto funcione: frontend separado (Next.js), Docker, SQLAlchemy/Alembic y versión móvil

## Límites de seguridad (no negociables)
- No da consejos para enfermedades, alergias ni condiciones médicas: en esos casos recomienda acudir a un profesional.
- **Filtro de seguridad antes de generar cualquier plan:** si el jugador es menor de 18 años o declara alergias o intolerancias, condiciones médicas que afecten a la alimentación (celiaquía, diabetes, enfermedad renal o digestiva…) o un trastorno de la conducta alimentaria, no se genera plan y se le recomienda acudir a un profesional.
- No genera dietas agresivas de pérdida de peso ni restricciones calóricas. No fija objetivos de peso ni de composición corporal.
- Las cifras nuevas (calorías, altura, edad, composición corporal, objetivos de ganar masa) solo entran con el visto bueno del dietista-nutricionista. El dossier para su validación está en Claude Docs (enlace en `docs/estado.md`).
- Las reglas nutricionales se basan en guías publicadas de nutrición deportiva, con la fuente citada en el código, y se marcan como "pendiente de validar por un dietista-nutricionista". No se inventan cifras.
- La app muestra un aviso visible: es orientación general y no sustituye a un profesional.
- **Ningún jugador real usa la app hasta que el dietista-nutricionista valide las reglas.** Mientras tanto, solo se usa para desarrollar y probar.

## Seguridad del flujo
- **El servidor vuelve a validar todo en cada petición.** Los campos ocultos los puede cambiar cualquiera desde el navegador: se revalidan las sesiones y sus límites, nunca se aceptan objetivos nutricionales enviados por el navegador y ningún campo puede desactivar el filtro.
- **El filtro de seguridad se ejecuta en el servidor antes de cada generación y de cada regeneración.**
- **La respuesta de la IA es una entrada no confiable:**
  - Se valida con Pydantic y se rechazan los campos de más.
  - Nunca se ejecuta ni se usa como SQL o HTML lo que devuelva la IA (Jinja2 escapa el HTML).
  - Se limita el tamaño de la respuesta y se controlan los tiempos de espera y los errores del proveedor.
  - No se envían a la IA datos personales que no hagan falta.
  - Se ignoran las instrucciones que aparezcan dentro de nombres de alimentos o recetas.
- Pydantic comprueba la **forma** de los datos, no que sean nutricionalmente correctos. Eso lo comprueba la verificación de dominio (macros contra los rangos).
- **Las explicaciones que ve el jugador** ("más hidratos hoy porque…") salen del motor de reglas, nunca de una justificación del modelo.

## Metodología de trabajo
Soy estudiante y estoy aprendiendo Python. El objetivo es que entienda cada pieza del proyecto.
- Antes de escribir código, propón un plan corto y espera mi OK.
- Trabaja en pasos pequeños: un cambio que se pueda probar cada vez.
- Explica el porqué de cada decisión técnica, no solo el qué.
- **Modo actual (desde 2026-12-07, hasta terminar v0.1): Claude escribe todo el código** de los pasos que quedan, explicando brevemente el porqué, y para cuando haya algo que probar en el navegador. Los fallos puestos a propósito están en pausa. Al terminar v0.1 se vuelve a la regla de abajo.
- **La lógica central la escribo yo:** clasificación de días, motor de reglas, filtro de seguridad y verificación de los macros. Tú me planteas el problema, me das pistas y revisas mi código. No me des la solución salvo que te la pida.
- Lo repetitivo (configuración, plantillas HTML, boilerplate) lo puedes escribir tú, explicándome qué hace.
- Los nombres de funciones de librería dímelos directamente; no hace falta que los busque yo.
- Cada función con lógica lleva su test en pytest.
- Commits pequeños, con mensajes claros en español.
- **Antes de cada commit** (desde 2026-12-17): Claude pasa `/code-review` sobre los cambios, explica lo que encuentre y corrige lo que el usuario acepte. Después el usuario hace el commit.
- Nunca subas secretos: las claves van en `.env`, que está en `.gitignore`.
- No instales dependencias ni cambies sus versiones sin explicar por qué. No reformatees archivos que no tengan que ver con la tarea. Los commits los hago yo.

### Definición de terminado
Una tarea está terminada cuando:
1. Cumple lo acordado.
2. Tiene sus tests, que cubren también las entradas raras y los casos límite.
3. Se ha ejecutado **toda** la batería de `pytest` y se conoce el resultado. Nunca se afirma que un test pasa sin haberlo ejecutado.
4. No rompe nada de lo que ya funcionaba.
5. Si cambia una decisión, se actualiza `docs/decisiones.md`.
6. Claude resume qué archivos ha cambiado y qué queda pendiente.

### Comandos (Windows, desde la raíz del proyecto)
- Activar el entorno: `.venv\Scripts\activate`
- Instalar dependencias: `pip install -r requirements.txt`
- Arrancar la app: `uvicorn app.main:app --reload`, en el terminal de VS Code, no con `!`, porque bloquea la sesión
- Tests: `pytest -v`

### Revisión de código (entrenar el criterio)
- Cuando Claude escribe código con algo que aprender (no HTML trivial ni configuración), lo entrega marcado como `🔍 REVISIÓN` y yo lo reviso antes de aceptarlo.
- Mi revisión responde siempre: 1) ¿qué hace, en una frase? 2) ¿qué pasa con una entrada rara? 3) ¿qué cambiarías y por qué? 4) ¿lo aceptas: sí o no?
- Claude corrige mi revisión: qué vi bien y qué se me escapó.
- Fallos puestos a propósito: en más o menos 1 de cada 3 revisiones, Claude mete un fallo sutil sin avisar. Solo en bloques `🔍 REVISIÓN`, nunca en la lógica que escribo yo ni en código de seguridad (filtro, validación de entradas y tratamiento de la respuesta de la IA).
- Regla de seguridad: el código de una revisión no se commitea hasta que Claude revela si había fallo puesto. La revelación se hace siempre en la misma sesión, justo después de mi veredicto.

## Contexto entre sesiones
- `docs/estado.md`: qué está hecho, qué es lo siguiente y qué problemas hay abiertos. Léelo al empezar cada sesión y actualízalo al terminar.
- `docs/decisiones.md`: registro breve de cada decisión de diseño y su porqué.
- `docs/revision_arquitectura.md`: propuestas de mejora por fases, con sus fuentes (2026-12-12).

## Versión actual: v0.1
**Objetivo:** una página web donde introduzco mi semana a mano y recibo un plan de comidas por día.
- Formulario: para cada día de la semana, de 0 a 3 sesiones (normalmente 1 o 2). Cada sesión tiene tipo (pista, gimnasio o partido), hora, duración e intensidad (suave, media o fuerte, o RPE de 1 a 10 si el jugador lo prefiere). Además, el peso corporal en kg (las reglas se expresan en g/kg).
- Gustos por rechazo: sobre el plan generado, el jugador marca los alimentos que no quiere y se regenera el plan sin ellos. Sin base de datos, la semana y la lista de rechazados viajan en campos ocultos del formulario.
- El backend clasifica los días (incluido "día antes de partido") y aplica las reglas.
- **Filtro de seguridad** (menores, alergias, intolerancias, condiciones médicas y TCA) antes de generar el plan.
- El código genera el plan con el catálogo de platos y verifica que cumple los objetivos.
- La página muestra el plan por día, con el motivo de cada ajuste (por ejemplo, "más hidratos hoy porque mañana hay partido").
- **Hidratación:** para cada sesión, orientación antes (mL según el peso y franja horaria según la hora de la sesión), durante (beber según la sed en cada cambio) y después (reponer con algo salado), más una base diaria orientativa. La calcula el motor de reglas, no la IA.
- **Calculadora de pesaje** (página aparte): peso antes y después más lo bebido → sudor perdido, % del peso perdido y litros a reponer.

**Fuera de alcance en v0.1:** login, base de datos, Google Calendar, despliegue y móvil.

## Hoja de ruta
- v0.2: perfil del jugador (los datos que valide el dietista), base de datos y login
- v0.3: ampliar el catálogo de platos (el catálogo con CIQUAL y los macros calculados en código se adelantaron a v0.1) y lista de la compra (cantidades, sin precios)
- v0.4: calendario editable con fechas reales (crear, editar y borrar sesiones)
- v0.5: despliegue en la nube y piloto con jugadores de mi equipo, con las reglas ya revisadas por el dietista
- Después: seguimiento (peso, cumplimiento, sensaciones), Google Calendar, versión para equipos (datos de salud: RGPD art. 9, se diseñará aparte), frontend separado y PWA o app móvil