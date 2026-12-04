# Planificador de comidas para jugadores de futsal

## Qué es
App web que genera un plan semanal de comidas para jugadores de futsal según su calendario de entrenos y partidos, sus gustos y (desde v0.3) su presupuesto.

**Público:** jugadores de futsal adultos, desde amateurs hasta profesionales. La idea es dar el máximo valor de forma barata, con prioridad en quienes no pueden pagar un nutricionista. Más adelante, posible versión para equipos.

**Objetivo:** construir un producto real y profesional, que también me sirva a mí como jugador profesional. Aprender (Python, APIs, IA, cloud) es el medio. Lo que la hace profesional son las reglas validadas por un dietista-nutricionista, los cálculos en código con tests y las pruebas con usuarios reales, no el número de tecnologías. Primero será una app web; la versión móvil vendrá más adelante.

## Regla principal de arquitectura: la IA propone y el código verifica
1. **Calendario** → cada día tiene de 0 a 3 sesiones (pista, gimnasio o partido) y se clasifica: partido, día antes de partido, carga baja, media, alta o muy alta según sus sesiones, o descanso.
2. **Motor de reglas** (Python) → cada tipo de día tiene sus objetivos nutricionales y horarios.
3. **IA** → propone recetas que cumplan esos objetivos, los gustos y el presupuesto. Devuelve JSON.
4. **Código** → comprueba que el plan cumple los objetivos y el presupuesto. Si no, se lo devuelve a la IA para que lo ajuste.

La IA nunca decide los objetivos nutricionales ni calcula precios. Eso lo hace siempre el código.

## Stack
- Backend: Python 3.11+ con FastAPI
- Frontend (v0): HTML con plantillas Jinja2 y el mínimo JavaScript posible
- IA: API de Claude, con la respuesta JSON validada con Pydantic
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

## Metodología de trabajo
Soy estudiante y estoy aprendiendo Python. El objetivo es que entienda cada pieza del proyecto.
- Antes de escribir código, propón un plan corto y espera mi OK.
- Trabaja en pasos pequeños: un cambio que se pueda probar cada vez.
- Explica el porqué de cada decisión técnica, no solo el qué.
- **La lógica central la escribo yo:** clasificación de días, motor de reglas, filtro de seguridad, verificación de los macros y verificación del presupuesto. Tú me planteas el problema, me das pistas y revisas mi código. No me des la solución salvo que te la pida.
- Lo repetitivo (configuración, plantillas HTML, boilerplate) lo puedes escribir tú, explicándome qué hace.
- Los nombres de funciones de librería dímelos directamente; no hace falta que los busque yo.
- Cada función con lógica lleva su test en pytest.
- Commits pequeños, con mensajes claros en español.
- Nunca subas secretos: las claves van en `.env`, que está en `.gitignore`.

### Revisión de código (entrenar el criterio)
- Cuando Claude escribe código con algo que aprender (no HTML trivial ni configuración), lo entrega marcado como `🔍 REVISIÓN` y yo lo reviso antes de aceptarlo.
- Mi revisión responde siempre: 1) ¿qué hace, en una frase? 2) ¿qué pasa con una entrada rara? 3) ¿qué cambiarías y por qué? 4) ¿lo aceptas: sí o no?
- Claude corrige mi revisión: qué vi bien y qué se me escapó.
- Fallos puestos a propósito: en más o menos 1 de cada 3 revisiones, Claude mete un fallo sutil sin avisar. Solo en bloques `🔍 REVISIÓN`, nunca en la lógica que escribo yo.
- Regla de seguridad: el código de una revisión no se commitea hasta que Claude revela si había fallo puesto. La revelación se hace siempre en la misma sesión, justo después de mi veredicto.

## Contexto entre sesiones
- `docs/estado.md`: qué está hecho, qué es lo siguiente y qué problemas hay abiertos. Léelo al empezar cada sesión y actualízalo al terminar.
- `docs/decisiones.md`: registro breve de cada decisión de diseño y su porqué.

## Versión actual: v0.1
**Objetivo:** una página web donde introduzco mi semana a mano y recibo un plan de comidas por día.
- Formulario: para cada día de la semana, de 0 a 3 sesiones (normalmente 1 o 2). Cada sesión tiene tipo (pista, gimnasio o partido), hora, duración e intensidad (suave, media o fuerte, o RPE de 1 a 10 si el jugador lo prefiere). Además, el peso corporal en kg (las reglas se expresan en g/kg).
- Gustos por rechazo: sobre el plan generado, el jugador marca los alimentos que no quiere y se regenera el plan sin ellos. Sin base de datos, la semana y la lista de rechazados viajan en campos ocultos del formulario.
- El backend clasifica los días (incluido "día antes de partido") y aplica las reglas.
- **Filtro de seguridad** (menores, alergias, intolerancias, condiciones médicas y TCA) antes de generar el plan.
- La IA genera el plan y el código valida que el JSON tiene el formato correcto.
- La página muestra el plan por día, con el motivo de cada ajuste (por ejemplo, "más hidratos hoy porque mañana hay partido").

**Fuera de alcance en v0.1:** presupuesto, login, base de datos, precios reales, Google Calendar, despliegue y móvil.

## Hoja de ruta
- v0.2: perfil del jugador (los datos que valide el dietista), base de datos y login
- v0.3: catálogo pequeño de alimentos con nutrientes de la BEDCA, macros calculados y verificados en código (la IA solo elige alimentos y cantidades), lista de la compra y presupuesto semanal con tabla de precios propia
- v0.4: calendario editable con fechas reales (crear, editar y borrar sesiones) y orientación de hidratación
- v0.5: despliegue en la nube y piloto con jugadores de mi equipo, con las reglas ya revisadas por el dietista
- Después: seguimiento (peso, cumplimiento, sensaciones), Google Calendar, versión para equipos (datos de salud: RGPD art. 9, se diseñará aparte), frontend separado y PWA o app móvil