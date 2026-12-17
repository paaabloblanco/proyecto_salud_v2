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

## 2026-12-07. Claude escribe el código hasta sacar v0.1
**Decisión:** desde ahora y hasta terminar v0.1, Claude escribe todo el código que queda (hidratación, modelo del plan, filtro de seguridad, IA, planificador, gustos por rechazo y calculadora de pesaje). Los fallos puestos a propósito quedan en pausa. Siguen igual los límites de seguridad, los tests de cada función, ejecutar toda la batería de `pytest` y que los commits los hace el usuario. Claude para a mitad (tras hidratación, modelo del plan y filtro) para que el usuario pruebe en el navegador. Al terminar v0.1 se vuelve a escribir juntos: el usuario la lógica central y Claude lo repetitivo.
**Porqué:** lo pidió el usuario. Tener el producto entero funcionando cuanto antes permite probarlo como jugador y entender cómo encajan las piezas; después es más fácil aprender cada una sobre código que ya funciona.

## 2026-12-07. Hidratación en su propio módulo (paso 4c)
**Decisión:** la hidratación va en `app/hidratacion.py`, separada de `reglas.py`, que se queda solo con los macros. La franja "antes" se calcula restando horas en minutos con `%`, y si cae antes de medianoche se marca `antes_dia_anterior` ("desde la noche anterior"). El "durante" calcula el 2 % del peso en kg y cambia el momento según la sesión (cambios y pausas en pista y partido, descansos en el gimnasio).
**Porqué:** son reglas distintas con fuentes distintas. Un número en kg ("no pierdas más de 1,4 kg") se entiende mejor que un porcentaje. La frase del gimnasio evita hablar de "cambios", que allí no existen.

## 2026-12-07. Modelo del plan de la IA y verificación (paso 5)
**Decisión:** `app/plan.py`: `PlanSemana` (7 `DiaPlan`) → 3–7 `Comida` en orden de hora → 1–12 `Alimento` con `nombre`, `cantidad_g` y macros en gramos. Todos con `extra="forbid"`: un campo de más se rechaza. Con límites de tamaño (nombre ≤ 80 caracteres, ≤ 1500 g por alimento) y una comprobación de coherencia (los macros de un alimento no pueden sumar más que su cantidad). **En v0.1 los macros de cada alimento los estima la IA**, porque aún no hay catálogo; el código los suma (`totales()`) y `app/verificacion.py` compara cada día con su objetivo (hidratos y proteína en g, grasa en % de la energía con 4/4/9 kcal/g) y devuelve los problemas en texto. En v0.3 los macros los calculará el código con la BEDCA. `extra="forbid"` no se aplica a las reglas, que no vienen de fuera.
**Porqué:** sin catálogo no hay otra forma de tener nutrientes que verificar. Es un compromiso temporal y conocido: la IA estima, pero sigue sin decidir los objetivos, y el código comprueba los totales. Los textos de los problemas sirven para pedir el ajuste a la IA y nombran el día, el nutriente y el rango. `extra="forbid"` porque la respuesta de la IA es una entrada no confiable: un campo inesperado (p. ej. una "justificación") es señal de que algo va mal.

## 2026-12-07. Filtro de seguridad y errores del formulario (paso 5b)
**Decisión:** `app/filtro.py` con 4 preguntas sí/no (menor de 18, alergias o intolerancias, condición médica y TCA) en el mismo formulario. **Falla cerrado:** solo pasa si las 4 respuestas son exactamente `"no"`; un "sí" bloquea (página `profesional.html`) aunque falten otras, y una respuesta que falta o tiene un valor raro vuelve al formulario (422). El filtro se ejecuta antes que la lectura de la semana. Los errores de validación ya no dan un 500: se vuelve al formulario con un 422, mensajes en castellano que nombran el día y el hueco real de la sesión, y lo que el jugador había escrito. La lectura del formulario pasa a `app/formulario.py`, que construye un dict y valida con `Semana.model_validate`, para que los errores traigan su posición (día y sesión).
**Porqué:** un filtro que deja pasar una respuesta que falta no protege a nadie. Rellenar de nuevo los 21 huecos por un error es frustrante, y con el formulario relleno se corrige en segundos. Los mensajes de Pydantic salen en inglés y son técnicos.

## 2026-12-07. La IA será Gemini en lugar de Claude
**Decisión:** el paso 6 usa la API de Gemini (Google). La clave va en `.env` como `GEMINI_API_KEY` y el modelo en `MODELO_IA`. Sustituye a la decisión del 2026-11-12 sobre el modelo de IA (`claude-opus-5-5` por defecto). La librería (`google-genai`) se añadirá a `requirements.txt` en el paso 6, y `anthropic` se quitará entonces.
**Porqué:** lo eligió el usuario. Tiene una capa gratuita que vale para desarrollar. Gracias a la regla de tener la IA detrás de `app/ia.py`, el cambio solo afecta a ese módulo. **Ojo para la v0.5:** en la capa gratuita Google puede usar los datos enviados para mejorar sus productos. Mientras solo se usen datos de prueba no importa, pero antes del piloto con jugadores reales habrá que pasar a la capa de pago o revisar sus condiciones, y en cualquier caso no enviar datos personales que no hagan falta.

## 2026-12-07. Módulo de IA (paso 6)
**Decisión:** `app/ia.py` con `generar_plan(semana, objetivos, rechazados, modelo=None) -> PlanSemana`. Máximo 2 intentos: si la respuesta es demasiado larga (> 60.000 caracteres), no es JSON válido para `PlanSemana` o no cumple los objetivos (`problemas_plan`), se repite una vez enviando la lista de problemas. Si vuelve a fallar, se lanza `ErrorIA` con un mensaje para el jugador. El proveedor está aislado en `ModeloGemini` (cualquier clase con `generar(instrucciones, mensaje) -> str` sirve), con `response_json_schema` sacado de `PlanSemana`, un tiempo de espera de 120 s y un máximo de tokens. Los errores del proveedor se convierten en `ErrorIA` y el detalle va al log. A la IA le llegan el tipo de día, las sesiones (hora, tipo y duración) y los rangos en gramos, en JSON: **ni el peso ni las respuestas del filtro**. Los rechazados viajan dentro del JSON, como datos. `app/config.py` lee `.env` con `pydantic-settings` solo cuando hace falta y guarda la clave como `SecretStr`. `requirements.txt`: se añade `google-genai==3.7.0` y se quita `anthropic`.
**Porqué:** así se cumple lo de "nunca se muestra un plan que no pasa la verificación". Un solo reintento limita el coste y la espera. Con el proveedor detrás de un método, los tests usan un modelo falso (sin internet, sin clave ni coste) y cambiar de proveedor solo toca una clase. Leer `.env` tarde permite que la web sin IA y los tests funcionen sin clave. Mandar los datos en JSON hace que un texto raro del jugador siga siendo un dato entre comillas y no rompa el mensaje.

## 2026-12-07. Ajustes de Gemini tras la primera prueba real (paso 6)
**Decisión:** (1) A Google se le manda un **esquema simplificado** (`esquema_para_ia()`): solo la estructura, sin mínimos, máximos, longitudes ni formatos. Los límites los sigue comprobando Pydantic. (2) `thinking_level=LOW` y un tiempo de espera de 240 s (la librería lo manda también como plazo a Google). (3) Reintentos automáticos de la librería solo para 500 y 503 (3 intentos, esperas de 2 s en adelante). (4) Mensajes distintos para el jugador según el error: cuota (429), otro error de cliente (4xx) o servicio caído (5xx, tiempo de espera). (5) En `Alimento`, el nombre y la cantidad van antes que los macros. (6) AFC desactivado. Modelo de pruebas: `gemini-3.5-flash-lite` (`gemini-3.8-flash` daba 503 por saturación).
**Porqué:** (1) con el esquema completo, Google respondía con un 400 "too many states" por los límites numéricos y de longitud. El esquema solo orienta a la IA; la verificación es nuestra, así que no se pierde seguridad. (2) Con el razonamiento por defecto tardaba más de 2 min y Google cortaba con un 504; si se equivoca en algún gramo, lo detecta la verificación y se reintenta. (3) Los 500 y 503 son pasajeros. El 504 no se reintenta porque cada intento puede durar minutos, ni el 429 porque la cuota no vuelve en segundos. (4) "No responde" era engañoso para un error de configuración o de cuota. (5) La IA escribe el JSON en orden: tiene que decidir el alimento antes de estimar sus macros.

## 2026-12-07. Cifra a la que apuntar y reintentos con números concretos (paso 6)
**Decisión:** (A) Cada día del mensaje a la IA lleva, además de los rangos, `hidratos_objetivo_g`, `proteina_objetivo_g` y `grasa_objetivo_porcentaje`: el centro del rango (`Rango.centro()`). Las instrucciones le piden apuntar a esas cifras y sumar los macros de cada día antes de responder. (B) Cada problema de `verificacion.py` dice cuánto falta o sobra y a qué cifra apuntar (`pista_ajuste`): "proteína: 100 g; debe estar entre 112 y 154 (faltan 12 g; apunta a unos 133 g)". La diferencia se redondea hacia arriba, con un mínimo de 1. Lo que verifica el código sigue siendo el rango.
**Porqué:** en la primera prueba que llegó a la verificación, Gemini (`flash-lite`, razonamiento bajo) se quedó corto los dos intentos: proteína de 100 a 109 g con un mínimo de 112, e hidratos un 2–4 % por debajo. El fallo era sistemático (siempre por debajo y cerca del borde), no aleatorio: con solo un rango, la IA se queda en el borde de abajo y su error al sumar la saca fuera. Con una cifra central tiene margen, y con una corrección concreta sabe cuánto subir. Se descartaron por ahora más intentos o más razonamiento (más cuota y tiempo, sin atacar la causa) y que el código reescale cantidades (con macros estimados por la IA, subir uno descuadra otro). La solución de fondo es la de v0.3: macros calculados por el código con la BEDCA.

## 2026-12-07. Redondeos que no cambian la conclusión y 3 intentos (paso 6)
**Decisión:** (1) En los textos de los problemas, el valor fuera del rango se redondea **hacia fuera** (`valor_mostrado`: 19,6 con mínimo 20 → "19") y los límites **hacia dentro** (`limites_mostrados`: 114,4–157,3 → "115–157"). Los límites que se mandan a la IA usan el mismo redondeo. Antes de `floor`/`ceil` se hace `round(x, 6)` para evitar errores de los decimales binarios. (2) `MAX_INTENTOS` pasa de 2 a 3.
**Porqué:** (1) en la prueba real salió "grasa: 20 %; debe estar entre 20 y 35": el valor real (~19,6) se mostraba redondeado y parecía estar dentro. Con límites redondeados con `round`, la IA podía apuntar a 114 cuando el mínimo real era 114,4 y fallar. Redondear hacia dentro hace que quien apunte al límite mostrado cumpla seguro. (2) Con A y B, la IA pasó de 8 problemas a 1 en el segundo intento, a 0,4 puntos del rango: converge, así que un tercer intento tiene muchas opciones de pasar. El coste es más espera y más cuota solo cuando los dos primeros fallan. No se amplían los rangos para aceptar un "casi": eso sería inventar una tolerancia sin el dietista.

## 2026-12-08. Instrucciones de calidad del menú en el prompt (paso 6)
**Decisión:** las instrucciones de la IA llevan un bloque "Calidad del menú": verdura en la comida y en la cena, fruta varias veces al día, variedad de hidratos y de proteína (el pan, no en todas las comidas; el mismo plato principal, como mucho dos veces), aceite solo donde se usa de verdad (nunca con leche, cereales, yogur ni fruta) y la grasa subida con alimentos que la llevan de forma natural. Además, la comida previa a una sesión, rica en hidratos y baja en grasa y fibra (UEFA 2021, pendiente de validar). Sin cifras nuevas.
Se añade después (misma fecha): no hace falta elegir versiones desnatadas, light ni magras, y variar los desayunos.
**Porqué:** el primer plan válido cumplía los números, pero tenía pocas verduras, unos 430 g de pan en un día y aceite en un desayuno de avena con leche, puesto ahí para cuadrar la grasa. El código no verifica estas reglas (solo orientan a la IA): los macros siguen siendo lo único que se comprueba. En la segunda prueba, el primer intento elegía casi todo desnatado o magro y 4 días quedaban por debajo del 20 % de grasa, y el desayuno se repetía 5 días.

## 2026-12-11. La carga del día se elige por horas de entreno, no por número de sesiones
**Decisión:** `carga_del_dia` usa la sesión más dura del día y sus minutos totales (de todas las sesiones, también las suaves). Solo suaves → baja, dure lo que dure. Alguna media → media hasta 2 h y alta si pasa de 2 h. Alguna fuerte → alta hasta 2 h y muy alta si pasa de 2 h. Desaparece la regla "2 o más sesiones con alguna fuerte → muy alta". No cambia ninguna cifra en g/kg; cambia qué días caen en cada banda. Pendiente de validar por el dietista (dossier V22–V25 y pregunta sobre V9 en las dudas abiertas).
**Porqué:** a 70 kg, la banda muy alta (centro 8,5 g/kg) llevaba a ~590 g de hidratos y ~3.700 kcal, y bastaba una doble sesión corta (p. ej., 30 min de gimnasio + 60 de pista) para caer en ella. Las guías expresan los hidratos por horas al día (SEÑ 2025: 1–2 h moderadas → 5–7 g/kg; 2–3 h intensas → 7–10 g/kg) y ACSM define "ligera" por la intensidad (técnica o recuperación), no por la duración, por eso las suaves no suben de baja. El corte de 2 h sale de esas horas. Se descartó que la IA interpretara el título de la sesión: la IA no decide objetivos y el título podría usarse para manipularla. Si se quiere distinguir tipos de entreno, será con un desplegable que interprete el código.

## 2026-12-11. El plan de comidas se pide con un botón aparte (paso 7)
**Decisión:** `POST /plan` sigue mostrando los objetivos al instante. Debajo, el botón "Generar plan de comidas" reenvía en campos ocultos lo que escribió el jugador a `POST /plan/comidas`, que vuelve a pasar el filtro y a validar la semana (`comprobar_peticion`, común a las dos rutas), calcula los objetivos y llama a la IA (`app/planificador.py`). La llamada va en `run_in_threadpool` porque `generar_plan` bloquea durante minutos. Si falla (`ErrorIA`), se muestra el mensaje con un botón para reintentar (código 503). Un JavaScript mínimo desactiva el botón al pulsarlo y avisa de la espera.
**Porqué:** la IA tarda de 1 a 3 minutos y gasta cuota: así se llama solo cuando el jugador quiere. Los campos ocultos son la base del paso 6b (regenerar sin los alimentos rechazados). Como cualquiera puede cambiarlos desde el navegador, el servidor no se fía de ellos (`CLAUDE.md`, seguridad del flujo). Sin el hilo aparte, mientras se espera a la IA el servidor no podría atender a nadie más.

## 2026-12-12. Catálogo de platos en lugar de menús inventados por la IA
**Decisión:** los menús saldrán de un catálogo de platos revisados (`app/datos/platos.json`) hechos con alimentos de una tabla oficial (`app/datos/alimentos.json`). El código calcula los macros, elegirá los platos y ajustará las raciones. La IA solo adaptará platos: si al jugador no le gusta un ingrediente, elegirá un sustituto de una lista cerrada, y el código lo comprobará y recalculará. Esto adelanta parte de la v0.3 y sustituirá al paso 6b. Pasos: (1) 8 platos de prueba; (2) montar el día ajustando raciones; (3) unos 30 platos y la semana; (4) conectarlo a la web; (5) cambiar ingredientes con la IA. Hasta el paso 4, la web sigue usando la IA como antes.
La fuente de nutrientes es **CIQUAL 2025** (Anses, Licencia Abierta, citando la fuente) y no la BEDCA. Se usa proteína = N x 6,25, hidratos sin fibra, y "trazas" o "< x" como 0. `Alimento` admite un 0,5 % de margen de redondeo (el aceite de CIQUAL suma 100,15 g por 100 g). Platos y raciones: propuesta propia, pendiente de validar por el dietista.
**Porqué:** los menús de la IA cumplían los números con combinaciones que nadie comería, y esos números los estimaba la propia IA. En un estudio de 2026 (doi.org/10.3390/nu18142363), Gemini daba 1.965 kcal de media cuando se le pedían 2.500. Un sistema con 90 comidas españolas hechas por nutricionistas (PMC12390980) acertó un 98 % en calorías, con perfiles simulados. Además, un dietista puede revisar 30 platos, pero no menús infinitos. La BEDCA solo permite uso personal, educativo o no comercial sin autorización expresa.

## 2026-12-12. Cómo se ajustan las raciones del día (catálogo, paso 2)
**Decisión:** `montar_dia` prueba tamaños de 0,5 a 1,4 veces la ración del catálogo para tres bloques: hidratos, proteína y grasa. Verdura, fruta, lácteos y dulce no cambian. El ingrediente principal de comidas y cenas tiene un mínimo (`minimo_g` en `platos.json`, p. ej. 100 g de pollo). Las raciones y los mínimos son para 70 kg y se reducen en proporción por debajo de ese peso. Se queda la combinación que cumple el objetivo más cerca del centro de los rangos y cambiando menos los platos. Si no hay ninguna, o los hidratos quedan en el 10 % de abajo del rango, añade un extra rico en hidratos, y como mucho dos. El resultado pasa por la verificación de siempre (`problemas_dia`); si no hay solución, `DiaImposible`. Los alimentos rechazados descartan el plato entero (`sin_rechazados`) hasta que la IA sepa cambiar ingredientes (paso 5). Los límites de ración están pendientes de validar por el dietista.
**Porqué:** son solo 1.000 combinaciones, así que probarlas todas es rápido, se entiende y no necesita una librería de optimización. El tope de 1,6 daba platos de 480 g de arroz; con 1,4 el resto va a un tentempié y entre 45 y 90 kg hay solución para todo. Sin mínimos salían 75 g de pollo en un plato principal; con mínimos iguales para todos, a 50 kg fallaban 11 de 16 días de partido, por eso dependen del peso.

## 2026-12-12. Revisión de arquitectura y corrección sobre Gemini
**Decisión:** se mantiene la arquitectura actual (un solo programa, módulos pequeños). Las propuestas de cambio están en `revision_arquitectura.md` y pasarán a este registro cuando el usuario las apruebe.
**Corrección** a la entrada de 2026-12-07 sobre Gemini: en el EEE, Google aplica a la capa gratuita las condiciones de datos de la de pago (no usa lo enviado para mejorar sus productos). Aun así, para ofrecer la app a usuarios del EEE exige la capa de pago.
**Porqué:** con dos rutas, añadir capas o servicios daría trabajo sin resolver ningún problema real. Lo urgente es que la web use el catálogo.

## 2026-12-17. Corrección: el catálogo empezó con 10 platos
**Corrección** a la entrada de 2026-12-12 "Catálogo de platos en lugar de menús inventados por la IA": el paso 1 no se hizo con 8 platos de prueba, sino con 10 platos y 3 extras ricos en hidratos (`app/datos/platos.json`) y 34 alimentos de CIQUAL (`app/datos/alimentos.json`). El resto de la decisión no cambia.
**Porqué:** el registro no se reescribe; las correcciones se añaden al final.

## 2026-12-17. Segunda opinión externa: qué se adopta
**Decisión:** (1) `pydantic==2.14.3` se declara en `requirements.txt` (es la versión ya instalada). (2) La web dirá siempre si un alimento es cocido o dará el peso en crudo (paso 4). (3) Antes de ampliar a 30 platos se comprueba cada código de CIQUAL. (4) El cambio de ingredientes se hace primero con reglas y después con la IA, que solo elige IDs de una lista cerrada; se comparan con 20–30 casos y la IA solo se queda si mejora el producto. Cada llamada a la IA se registra (modelo, versión del prompt, tiempo, tokens y resultado de la validación), sin datos personales. (5) **No** se usa RAG para explicar recomendaciones al jugador. Detalle en `revision_arquitectura.md` (puntos 15–20).
**Porqué:** (1) se importa directamente en 9 módulos; si solo llega como dependencia de otro paquete, una actualización de ese paquete puede cambiarla sin aviso. (2) Casi todo el mundo pesa el arroz y la pasta en crudo: "250 g de arroz" sin más puede llevar a comer unas 2,5 veces más. (3) Que el nombre se parezca no basta: la preparación tiene que coincidir con la referencia. (4) Usar IA donde aporta valor medido, no por usarla; 20–30 casos bastan para saber si merece la pena. (5) Las explicaciones al jugador salen del motor de reglas (`CLAUDE.md`), y las condiciones de Gemini prohíben dar consejo médico. Si se aprende RAG, será en una herramienta interna.

## 2026-12-17. Conectar la web antes de ampliar el catálogo
**Decisión:** orden para terminar v0.1: 3a (semana y horas con los 10 platos), 4 (web con el catálogo), 3b (30 platos), 5 (cambio de ingredientes) y 7b (pesaje).
**Porqué:** así se prueba el flujo completo cuanto antes y la web deja de mostrar macros estimados por la IA. Si algo falla al conectar, no se ha invertido trabajo en 20 platos más.

## 2026-12-17. Cómo se eligen los platos de la semana (paso 3a.1)
**Decisión:** `montar_semana` va día a día (de lunes a domingo). Ordena todas las combinaciones de un plato por momento: primero las que repiten menos platos del día anterior y, a igualdad, las que usan platos menos vistos esa semana. Monta la primera que cumple el objetivo (`montar_dia`). Si tras los rechazos solo queda un plato para un momento, se repite. Si ningún plato cumple un día, `DiaImposible` con el nombre del día. Los extras no cuentan para la variedad. No se mira si el domingo repite con el lunes siguiente.
**Porqué:** "la primera que cumple, en un orden de más a menos variada" es fácil de entender, de probar y de explicar, y con 10 platos son como mucho 36 combinaciones por día. Repetir es mejor que no dar plan. Una puntuación global de la semana se valorará con 30 platos si hace falta.
