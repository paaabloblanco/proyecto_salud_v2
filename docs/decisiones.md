# Registro de decisiones

Formato: fecha, decisión, porqué. Las decisiones se añaden al final y no se borran; si una cambia, se añade una nueva que la sustituye.

---

## 2026-11-12. Stack base (definido en CLAUDE.md)
**Decisión:** Python 3.11+, FastAPI, Jinja2 para el HTML, la API de Claude con validación Pydantic y pytest.
**Porqué:** el objetivo es aprender Python, APIs, IA y cloud. FastAPI usa Pydantic de forma nativa, así que la misma herramienta valida tanto los datos del formulario como el JSON de la IA. Con Jinja2 se evita tener un frontend separado mientras el foco está en el backend.

## 2026-11-12. La IA propone y el código verifica
**Decisión:** los objetivos nutricionales y los precios los calcula siempre el código. La IA solo propone recetas en JSON.
**Porqué:** el código es determinista y se puede testear; la IA no. Así las cifras con impacto en la salud son trazables a una fuente y no dependen de lo que "invente" el modelo.

## 2026-11-12. Estructura de carpetas de v0.1
**Decisión:** paquete `app/` con un archivo por pieza de la arquitectura (`calendario.py`, `reglas.py`, `ia.py`, `planificador.py`, `modelos.py`, `main.py`, `config.py`), plantillas en `app/templates/` y tests en `tests/`.
**Porqué:** cada responsabilidad está en su sitio. `calendario.py` y `reglas.py` son funciones puras, sin FastAPI ni IA, así que se testean rápido y sin internet. Las rutas solo reciben datos y pintan resultados; el planificador se podrá reutilizar en la versión móvil.

## 2026-11-12. Dependencias y entorno
**Decisión:** `venv` + `pip` + `requirements.txt`. Paquetes: fastapi, uvicorn[standard], jinja2, python-multipart, anthropic, pydantic-settings, pytest y httpx.
**Porqué:** `venv` viene con Python y no añade herramientas que aprender. `python-multipart` hace falta para leer formularios HTML; `httpx`, para el `TestClient`; `pydantic-settings` valida el `.env` al arrancar. El SDK `anthropic` trae `messages.parse(output_format=ModeloPydantic)`, que devuelve el JSON ya validado.

## 2026-11-12. Modelo de IA configurable
**Decisión:** `claude-opus-5-5` por defecto, definido en `.env` (`MODELO_IA`).
**Porqué:** se puede cambiar a uno más barato durante las pruebas sin tocar el código.

## 2026-11-12. Orden de construcción: de dentro hacia fuera
**Decisión:** primero los modelos de entrada, la clasificación y las reglas; después la web sin IA; después el esquema del plan; y al final la llamada a la IA.
**Porqué:** la lógica determinista es la base de "el código verifica". La IA cuesta dinero, es lenta y no es determinista, así que se integra cuando todo lo demás ya está probado. Definir el esquema antes que el prompt hace que la IA se adapte a nuestro contrato.

## 2026-11-12. Pedir el peso corporal en el formulario
**Decisión:** el formulario pide el peso en kg y las reglas se expresan en g/kg, como en las guías publicadas (p. ej., la posición conjunta ACSM/AND/DC de 2016, *Nutrition and Athletic Performance*). La altura no se pide.
**Porqué:** las cifras de las guías van en g/kg; sin el peso habría que inventar cantidades absolutas, y eso está prohibido. La altura no hace falta para estas reglas. Además, no pedirla evita cálculos tipo IMC que acercarían la app a consejos de peso, que están fuera de sus límites. El peso se introduce en el formulario y no se guarda en el código.

## 2026-11-12. Renombrar claude.md a CLAUDE.md
**Porqué:** es la convención que reconoce Claude Code en cualquier sistema operativo (en Linux y Mac importan las mayúsculas).

## 2026-11-12. Presupuesto y gustos se aplazan dentro de v0.1
**Decisión:** el paso 1 modela solo los días, la actividad, la hora y el peso. El presupuesto y los gustos se añadirán más adelante.
**Porqué:** se avanza con lo mínimo que necesitan la clasificación (paso 2) y las reglas (paso 3). El `CLAUDE.md` los sigue listando en v0.1, así que habrá que añadirlos antes de cerrar la versión.

## 2026-11-12. Los días se identifican del 1 (lunes) al 7 (domingo)
**Decisión:** el número no es un campo; lo da la **posición** en `Semana.dias`. En el código, `dias[0]` es el lunes y `dias[6]` el domingo; el 1–7 solo se usa al mostrar los días al usuario.
**Porqué:** es más sencillo. Como no hay un campo de número, no puede haber días repetidos y no hace falta validarlo. Coste: hay que recordar que Python empieza a contar desde 0.

## 2026-11-12. Prioridad al clasificar los días
**Decisión:** si se cumplen dos tipos a la vez, manda este orden: **partido > día antes de partido > la actividad elegida por el usuario**.
- Un entreno el día antes de un partido se clasifica como "día antes de partido".
- Con dos partidos seguidos, los dos días son "partido".
**Porqué:** si hay entreno el día antes de un partido, será muy suave, así que lo que importa para la nutrición es preparar el partido. Y un día con partido es siempre día de partido, aunque al día siguiente haya otro.

## 2026-11-12. La hora no se usa para clasificar los días (v0.1)
**Decisión:** la clasificación solo mira la actividad de cada día y la del siguiente.
**Porqué:** simplifica el paso 2. La hora se usará más adelante para colocar las comidas alrededor de las sesiones.

## 2026-11-12. Después del domingo viene el lunes de la misma semana (v0.1)
**Decisión:** para clasificar el domingo se mira el lunes de *esta* semana, como si la semana se repitiera. En el código: el día siguiente al de la posición `i` es el de la posición `(i + 1) % 7`.
**Porqué:** las semanas de entreno suelen ser iguales y así no hay que pedir nada más al usuario. Limitación conocida: si este lunes hay partido y el siguiente no, el domingo se clasifica como "día antes de partido" sin serlo. Es poco probable, porque los partidos suelen ser en fin de semana. Se revisará en v0.5, cuando Google Calendar dé las fechas reales.

## 2026-11-14. Revisión de código con fallos puestos a propósito
**Decisión:** el código que escribe Claude y tiene algo que aprender se entrega como `🔍 REVISIÓN`. Yo lo reviso con 4 preguntas fijas y Claude corrige mi revisión. En más o menos 1 de cada 3 revisiones hay un fallo sutil puesto a propósito, que se revela justo después de mi veredicto y siempre antes del commit.
**Porqué:** leer y juzgar código ajeno (también el de una IA) es una habilidad clave, y así no acepto nada a ciegas. Las preguntas fijas evitan el "parece bien" sin mirar. El fallo aleatorio obliga a revisar de verdad. Que no se pueda commitear sin la revelación garantiza que ningún fallo puesto se quede en el proyecto.

## 2026-11-14. Objetivos nutricionales como rangos (mínimo–máximo) (v0.1)
**Decisión:** cada objetivo de un tipo de día se guarda como un rango con mínimo y máximo, no como un valor único. Hidratos y proteína en g/kg (se multiplican por `peso_kg`). Las cifras salen de `docs/investigacion_nutricion.md`, con la fuente citada en el código y marcadas "pendiente de validar por un dietista-nutricionista".
**Porqué:** la IA nunca acierta un número exacto. Con un rango, el código puede verificar "cumple / no cumple" sin ambigüedad. Usar la misma forma para todos los nutrientes simplifica la verificación.

## 2026-11-14. Proteína: 1,6–2,2 g/kg todos los días (UEFA 2021) (v0.1)
**Decisión:** el rango de proteína es 1,6–2,2 g/kg/día y no cambia según el tipo de día. Fuente: Collins et al. 2021, UEFA expert group statement, Br J Sports Med, DOI 10.1136/bjsports-2019-101961.
**Porqué:** es la guía más reciente y específica de fútbol. Ninguna guía cambia la proteína según el día. El mínimo de 1,6 coincide con la meseta de Morton et al. 2018 y protege del riesgo principal, que es comer poco. Coste aceptado: al ser un mínimo más exigente que el de ACSM (1,2), habrá algún reintento más con la IA.

## 2026-11-14. Grasa: rango de % de energía, verificado después (v0.1)
**Decisión:** la grasa se guarda en el motor de reglas como un rango del 20–35 % de la energía (ACSM/AND/DC 2016; UEFA 2021), pero se comprueba cuando la IA devuelva el menú. La energía del menú se calcula a partir de sus gramos (4 kcal/g de hidratos y proteína, 9 kcal/g de grasa).
**Porqué:** a diferencia de los hidratos y la proteína, el objetivo de grasa depende de las calorías del propio menú, así que no puede convertirse en gramos antes de que exista. Así el motor de reglas tiene todos los objetivos y no se complica.

## 2026-11-22. Las reglas no guardan su tipo de día (v0.1)
**Decisión:** `REGLAS_POR_DIA` es un diccionario `TipoDia → ObjetivoDiaGporKg`, y la regla no tiene campo `tipo_dia`. El tipo se pasa como parámetro a `calcular_gramos`, y el resultado (`ObjetivoDiaGramos`) sí lo lleva.
**Porqué:** una sola fuente de verdad. Con el tipo escrito en la clave y también en la regla, se podían contradecir sin que nadie avisara. El resultado sí lo necesita porque viajará solo hasta la plantilla HTML. Un test comprueba que cada `TipoDia` tiene su regla.

## 2026-11-22. Dos clases: regla en g/kg y objetivo en gramos (v0.1)
**Decisión:** `ObjetivoDiaGporKg` (la regla) y `ObjetivoDiaGramos` (el objetivo de una persona) son clases distintas. El método `calcular_gramos` de la regla **crea** un objeto nuevo en lugar de modificar uno existente, y copia la grasa con `model_copy()`.
**Porqué:** con dos clases el tipo dice la unidad y no se mezclan g/kg con gramos. Crear un objeto nuevo hace que Pydantic lo valide (un peso negativo da error) y evita que un cambio en el resultado modifique la regla compartida por todos.

## 2026-11-22. El peso se valida solo en la entrada (v0.1)
**Decisión:** `calcular_gramos` no comprueba el peso: confía en `Semana`, que lo limita entre 30 y 200 kg. Un peso de 0 da 0 gramos (hay un test que lo documenta); uno negativo lo rechaza `Rango`.
**Porqué:** validar los datos una vez, en la frontera de entrada, evita repetir la misma comprobación en cada función.

## 2026-11-22. La fuente de las reglas va en un comentario (v0.1)
**Decisión:** las fuentes de `REGLAS_POR_DIA` se citan en un comentario encima del diccionario, no en un campo `fuente` de la regla.
**Porqué:** la fuente es para quien lee el código, no para el jugador ni para la IA. Un campo añadiría datos que nadie usa.

## 2026-11-23. El presupuesto pasa a v0.2
**Decisión:** el formulario de v0.1 no pide presupuesto. El campo y su verificación llegan juntos en v0.2, con la tabla de precios. Sustituye a la decisión del 2026-11-12 "Presupuesto y gustos se aplazan dentro de v0.1" en lo que toca al presupuesto.
**Porqué:** sin precios reales el código no puede comprobar el presupuesto, y la regla es que la IA nunca calcula precios. Pedir un dato que no se puede verificar no aporta nada.

## 2026-11-23. Gustos por rechazo, no por lista previa (v0.1)
**Decisión:** el formulario no pide gustos. Sobre el plan generado, el jugador marca los alimentos que no quiere y se regenera el plan excluyéndolos. Sin base de datos, la semana y la lista de rechazados viajan en campos ocultos (`<input type="hidden">`) de la página del plan. `Semana` no cambia en el paso 4; el modelo de los rechazados se decide en un paso nuevo, después de la IA (paso 6).
**Porqué:** es más fácil decir "esto no" a un plato que ves que escribir en frío una lista de gustos. HTTP no tiene memoria entre peticiones, así que el estado tiene que ir en la propia petición hasta que haya base de datos (v0.3). Límite: rechazar sirve para gustos, no para alergias; una alergia se deriva a un profesional (paso 8).

## 2026-12-04. De proyecto de aprendizaje a producto real
**Decisión:** el objetivo pasa a ser un producto real y profesional para jugadores de futsal adultos, de amateurs a profesionales, con prioridad en quienes no pueden pagar un nutricionista y con una posible versión para equipos más adelante. Aprender sigue siendo el medio y la metodología de trabajo no cambia. Se toma como inspiración un PRD externo ("FUTSAL NUTRI AI"), pero solo su visión de producto, no su plan: se descartan sus 69 tareas en paralelo, empezar por la autenticación y meter alergias dentro de la app.
**Porqué:** soy jugador profesional y tengo acceso a lo que más le faltaba al PRD: un dietista-nutricionista que valide las reglas y jugadores reales para probar la app. Eso hace profesional el producto, no el número de tecnologías. Lo ya construido (clasificación, reglas y `POST /plan`) es justo el "motor nutricional" que pedía el PRD, así que no se rehace nada.

## 2026-12-04. Filtro de seguridad en v0.1 (sustituye al paso 8)
**Decisión:** antes de generar cualquier plan, cuatro preguntas de sí o no: menor de 18 años, alergias o intolerancias (con los 14 alérgenos del Reglamento UE 1169/2011 como ayuda), condiciones médicas que afecten a la alimentación y trastornos de la conducta alimentaria. Una respuesta afirmativa detiene el proceso y recomienda acudir a un profesional. Se adelanta al paso 5b, antes de la IA.
**Porqué:** es la forma más simple de cumplir el límite de no aconsejar en esos casos. Gestionar alergias dentro de la app exigiría que la validación nunca fallara, y un fallo hace daño real. Los menores se excluyen porque sus necesidades dependen del crecimiento y las ecuaciones y la periodización de adultos no se aplican a ellos. El filtro no sustituye al aviso permanente, porque el usuario puede no decir la verdad.

## 2026-12-04. Se mantiene Python + Jinja2 en v0.x
**Decisión:** no se adoptan todavía Next.js/TypeScript, Docker ni SQLAlchemy/Alembic, que proponía el PRD. Se valorarán cuando el producto funcione y haya un motivo concreto. La IA sigue siendo Claude, detrás de `app/ia.py`.
**Porqué:** cada tecnología nueva es una curva de aprendizaje que retrasa el producto. Un frontend en TypeScript supone aprender un segundo lenguaje. Jinja2 basta para un piloto. Con la IA en un único módulo, cambiar de proveedor solo toca ese archivo, y no hace falta un "adaptador intercambiable" antes de necesitarlo.

## 2026-12-04. Altura, edad, calorías y composición corporal, pendientes del dietista
**Decisión:** no se piden ni se calculan hasta que el dietista lo valide. Sigue vigente la decisión del 2026-11-12 de no pedir la altura. Si algún día hacen falta calorías, la opción candidata es la ecuación de ten Haaf por peso (ten Haaf y Weijs 2014, PLoS One), como rango orientativo y nunca como techo.
**Porqué:** las reglas actuales solo necesitan el peso (g/kg). Las guías no fijan calorías ni un peso ideal, y una cifra de calorías visible invita a restringir. Esos datos solo sirven para estimar la energía, y no hay ningún factor de actividad validado para futsal. Decidir qué datos pedir le corresponde al dietista. El dossier recoge las opciones y las preguntas.

## 2026-12-04. Ideas técnicas que se toman del PRD
**Decisión:** se adoptan, cada una en su versión:
- Ya: unidades en el nombre de los campos (`peso_kg`, `volumen_ml`) y una constante `VERSION_MOTOR` en las reglas.
- v0.1: un plan que no pasa la verificación nunca se muestra en silencio. Tras un reintento fallido, se muestra un error.
- v0.2–v0.3: copia (snapshot) de los nutrientes de cada alimento dentro del plan guardado, para que los planes antiguos no cambien si cambia el catálogo, y un registro de cada generación de la IA (modelo, versión del prompt, resultado).
- Más adelante: si hay versión para equipos, los datos de salud son categoría especial (RGPD art. 9) y exigen consentimiento explícito, contratos con el club y cifrado. Se diseñará aparte.
**Porqué:** son baratas y dan trazabilidad, que es lo que permite que un dietista se fíe de la app. El resto del PRD (seguimiento, hidratación con registro, lista de la compra) queda en la hoja de ruta.

## 2026-12-04. Calendario con sesiones y carga del día (paso 4b)
**Decisión:** un día tiene de 0 a 3 sesiones (normalmente 1 o 2). Cada sesión tiene tipo (pista, gimnasio o partido), hora, duración en minutos e intensidad. La intensidad se da en 3 niveles (suave, media o fuerte) o, si el jugador lo prefiere, en RPE de 1 a 10, que se convierte en 1–3 suave, 4–6 media y 7–10 fuerte. La clasificación sigue esta prioridad: partido > día antes de partido > carga del día según sus sesiones (baja, media, alta o muy alta) > descanso (0 sesiones). Bandas de hidratos provisionales: baja 3–5 g/kg (ACSM ligera), media 4–6 (inferencia), alta 5–7 (ACSM moderada) y muy alta 7–10 (SEÑ 2025 y ACSM, 2–3 h/día). Se hace ahora, antes del paso 5. Sustituye a los tipos "entreno fuerte" y "entreno suave" y a la decisión del 2026-11-12 de que la hora no se usa (la hora se sigue sin usar para clasificar, pero ya es de cada sesión).
**Porqué:** en la vida real de un jugador hay días con gimnasio y pista, y "fuerte o suave" se queda corto. Un microciclo típico tiene MD+1 medio, MD-4 y MD-3 fuertes, MD-2 medio y MD-1 suave. Tres niveles son fáciles de rellenar, y el RPE es la escala de carga habitual en futsal, para quien quiera más precisión. Hacerlo antes del paso 5 evita rehacer el plan de la IA y los horarios de las comidas, que dependen del modelo del día. La conversión de RPE, la regla de combinación de sesiones y las bandas media y muy alta son propuestas propias y están en el dossier para el dietista (V22–V25).

## 2026-12-04. Se elimina el presupuesto
**Decisión:** la app no tendrá presupuesto ni tabla de precios. Sustituye a las decisiones del 2026-11-12 y del 2026-11-23 sobre el presupuesto. La lista de la compra se mantiene en v0.3, pero solo con cantidades.
**Porqué:** aporta poco frente a lo que cuesta. Exige mantener precios reales por país o tienda, distinguir el precio del paquete del de la cantidad usada y actualizarlos, y no mejora la calidad nutricional del plan, que es lo que diferencia a la app.

## 2026-12-04. Revisión externa de CLAUDE.md: qué se adopta y qué no
**Se adopta:**
- Validación en el servidor en cada petición (los campos ocultos no son de fiar) y filtro antes de cada generación y regeneración.
- La respuesta de la IA como entrada no confiable.
- Las explicaciones al jugador salen del motor de reglas.
- Una definición de terminado, que incluye no afirmar nunca que un test pasa sin ejecutarlo.
- Los comandos del proyecto en CLAUDE.md.
- Nunca poner fallos a propósito en código de seguridad.
- Ningún jugador real usa la app hasta la validación del dietista.

**No se adopta:**
- No usar el peso hasta la validación: impediría probar la app, y la salvaguarda real es que no haya usuarios reales antes.
- Un estado `unknown` en la clasificación: los modelos ya rechazan los datos incompletos al entrar.
- Separar CLAUDE.md en varios documentos: con unas 100 líneas, son más archivos que mantener sincronizados. Se revisará si pasa de ~150 líneas.
- Eliminar los fallos puestos a propósito: es el método de aprendizaje elegido y ya tiene salvaguardas (solo en bloques de revisión, revelación en la misma sesión y antes del commit).

**Porqué:** se adopta lo que da seguridad o calidad a bajo coste y se descarta lo que añade burocracia o frena el desarrollo sin reducir riesgos reales.

## 2026-12-04. Hidratación desde v0.1 (pasos 4c y 7b)
**Decisión:** la hidratación pasa de v0.4 a v0.1. El motor de reglas genera, para cada sesión, una orientación antes (**5–7 mL/kg** entre 4 y 2 h antes), durante (beber según la sed en cada cambio, con perder menos del 2 % como referencia) y después (reponer con agua y algo salado). La base diaria se muestra como "unos 2–2,5 L de agua total al día, contando la de los alimentos". Al final de v0.1 se añade una calculadora de pesaje en una página aparte.
**Porqué:** es importante para el rendimiento y es determinista: reglas por peso y por sesión, sin IA. Encaja en "el código calcula". Se elige el 5–7 mL/kg de la UEFA frente al 5–10 de ACSM por ser específico del fútbol y más prudente. La base de la EFSA cambia según el sexo (2,5 L en hombres y 2,0 L en mujeres), así que se da el rango para no pedir el sexo. "Según la sed" durante el partido se apoya en los datos de futsal de élite (García-Jiménez 2015: déficit de ~1 % bebiendo libremente gracias a los cambios ilimitados). No se da ninguna cifra de sodio porque ninguna guía la fija. La calculadora va al final porque no bloquea la IA. Todo queda pendiente de validar por el dietista.

## 2026-12-04. Detalles del paso 4b (sesiones y clasificación)
**Decisión:** (1) Si llegan a la vez intensidad y RPE, la sesión se **rechaza** (no se elige una en silencio). (2) Duración de 1 a 360 min. (3) Dos sesiones del mismo día **no pueden solaparse** (hora + duración); acabar a las 20:30 y empezar otra a las 20:30 sí vale. No se comprueba el cruce de medianoche con el día siguiente. (4) "Más de 2 h" significa **más de 120 min sumando todas las sesiones del día**, sea cual sea su intensidad, y 120 justos no cuenta (`MINUTOS_CARGA_MUY_ALTA` en `calendario.py`). (5) En el formulario, un hueco con el tipo vacío es "sin sesión" y el resto de sus campos se ignora. (6) Los datos de prueba compartidos van en `tests/ayudas.py` (módulo normal, no `conftest.py`, porque se usan en constantes de módulo, donde las fixtures no sirven). (7) **Excepción a la metodología:** la clasificación de días (`calendario.py`) y las bandas de `reglas.py` las escribió Claude, porque el usuario lo pidió.
**Porqué:** (1) los datos que se contradicen pueden clasificar mal el día; si llegan los dos es un formulario manipulado o un bug, y el servidor debe rechazarlo. Además, así el RPE no se pierde. (2) 0 min no es una sesión, y 6 h, aunque es irreal, frena errores de unidades. (3) Lo decidió el usuario: dos sesiones que se pisan son un error al rellenar. (4) Es la lectura literal de la regla del dossier (V22–V25), pendiente del dietista. (5) El `<select>` con "—" es la forma de decir "no hay sesión".
