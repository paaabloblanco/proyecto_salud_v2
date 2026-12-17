# Revisión de arquitectura (2026-12-12)

Son **propuestas**: las decisiones tomadas están en `decisiones.md`. Se leyó el código, se ejecutaron los tests (357 en verde), se hicieron pruebas contra la app en local y se contrastó con las fuentes del final.

## Veredicto
La base es buena y no hay que rehacer nada. El mayor problema (la IA estima los macros) ya tiene solución escrita, el catálogo, pero **la web todavía no la usa**.

## Lo que está bien y no tocaría
- Objetivos, cálculos y verificación en código, separados de la web y de la IA.
- El filtro y la validación se repiten en el servidor en cada ruta, y el filtro bloquea si falta una respuesta.
- La respuesta de la IA se trata como no confiable (tamaño, formato y dominio).
- La llamada lenta a la IA va en otro hilo, como recomienda OWASP para no bloquear el servidor.
- Un solo programa con módulos pequeños. Con dos rutas no hacen falta `APIRouter`, microservicios, Docker ni Next.js.

## Qué cambiaría

### Ahora (v0.1)
| # | Problema | Comprobado | Propuesta |
|---|---|---|---|
| 1 | La web enseña macros **estimados por la IA**; va contra "la IA no calcula los nutrientes" | `POST /plan/comidas` sigue usando `generar_plan` | Conectar el catálogo a la web **antes** de ampliarlo a 30 platos: semana y horas con los 10 que hay → web → más platos |
| 2 | **Escalón en la carga:** un minuto cambia mucho el objetivo | 70 kg, sesión fuerte: 120 min → centro 420 g de hidratos; 121 min → 595 g (+42 %) | Preguntar al dietista si conviene una transición gradual. No cambiar cifras antes |
| 3 | El catálogo no cubre todos los pesos que admite el formulario (30–200 kg) | Medido sin avena: 45–90 kg, siempre; carga muy alta falla casi siempre a 95 kg y siempre a 100 | Al conectar la web, mensaje claro cuando salga `DiaImposible`, nunca un error 500 |
| 4 | Los campos ocultos reenvían **todo** lo recibido, también campos desconocidos | Un campo inventado de 0,9 MB vuelve entero en la página | Lista cerrada de campos permitidos en `leer_formulario` |
| 5 | El trabajo reciente solo está en este ordenador | 2 commits sin subir y los pasos 1 y 2 del catálogo sin commit | Commit y `git push` al acabar cada sesión. **Hecho (2026-12-17):** todo subido en `f6b3e66` |

**Sobre el paso 5 (IA cambia ingredientes):** haría primero una versión **sin IA**, en la que el jugador elige entre sustitutos del mismo grupo. Es instantánea, gratis y no falla. La IA se añade encima si mejora la elección. Decide el usuario.

### Antes de v0.2 (base de datos y login)
| # | Problema | Propuesta |
|---|---|---|
| 6 | Solo están fijadas las dependencias directas: 8 de los 52 paquetes instalados. `pydantic` se importa directamente y no está en la lista; los tests van mezclados con producción | `uv` con `pyproject.toml` y `uv.lock`, o `pip-tools`. Separar las dependencias de desarrollo |
| 7 | Los tests solo se ejecutan a mano | GitHub Actions con `pytest` en cada push, con la misma versión de Python que se usa (3.14) |
| 8 | Las respuestas del filtro son datos de salud (RGPD, art. 9) | No guardarlas: basta con comprobarlas. Para lo que se guarde, consentimiento explícito, política de privacidad, borrado y valorar una evaluación de impacto (EIPD) |
| 9 | Hoy no hay cookies, así que el riesgo de CSRF es bajo; con login cambia | Token CSRF y cookies `HttpOnly`, `Secure` y `SameSite` desde el primer día |
| 10 | Un plan guardado no dirá con qué reglas se hizo | `VERSION_MOTOR` y versión del catálogo guardadas con cada plan |

### Antes del despliegue y el piloto (v0.5)
| # | Problema | Propuesta |
|---|---|---|
| 11 | Sin límite de tamaño ni de peticiones por usuario; `/plan/comidas` gasta cuota de IA | Límite de tamaño en el proxy y límite de peticiones por ruta |
| 12 | Sin cabeceras de seguridad y con `/docs` público | CSP, `nosniff`, `Referrer-Policy`; HTTPS y HSTS; desactivar `/docs` y `/openapi.json` |
| 13 | **Condiciones de Gemini** | Ver abajo |
| 14 | Reglas, platos y raciones sin validar | Veredicto del dietista. Sigue siendo el bloqueo principal y no depende del código |

## Segunda opinión externa (2026-12-17)
Una revisión externa del repositorio coincide en lo principal: IA solo para adaptar platos con una lista cerrada, primero restricciones obligatorias y después calidad, y no añadir tecnologías por modernizar. Lo que se toma:

| # | Punto | Cuándo |
|---|---|---|
| 15 | Declarar `pydantic` en `requirements.txt` (se importa en 9 módulos y solo llegaba como dependencia de otra) | **Hecho (2026-12-17):** `pydantic==2.14.3`, la versión ya instalada |
| 16 | **Cocido o en crudo:** la mayoría pesa el arroz y la pasta en crudo. Si la web dice "250 g de arroz" sin más, alguien comerá unas 2,5 veces más. Cada alimento debe decir su estado ("arroz cocido") o dar el peso en crudo | Paso 4 (conectar la web) |
| 17 | Comprobar uno a uno que cada código de CIQUAL es la preparación que dice el nombre (34 alimentos hoy) | Antes del paso 3b (30 platos) |
| 18 | Sustitución de ingredientes: primero reglas (sistema A), después IA con IDs comprobados por el código (sistema B), y compararlas con **20–30 casos** (validez, si es buena sustitución, tiempo y coste). La IA solo se queda si mejora el producto | Paso 5 |
| 19 | Registrar en cada llamada a la IA modelo, versión del prompt, tiempo, tokens y resultado de la validación, sin datos personales | Con el paso 5 o en v0.2 |
| 20 | Capas (presentación, casos de uso, dominio, infraestructura) solo como mapa mental: los módulos actuales ya encajan y no se crean carpetas | — |

**Lo que no se toma:** RAG para explicar recomendaciones al jugador. Choca con `CLAUDE.md` (las explicaciones salen del motor de reglas, nunca del modelo) y con las condiciones de Gemini (no dar consejo médico). Si se quiere aprender RAG, en una herramienta interna (buscar en las fuentes científicas al preparar el dossier), nunca en lo que ve el jugador.

## Condiciones de Gemini (versión del 2026-03-23)
- Para usuarios del EEE, Suiza o Reino Unido **solo se pueden usar los servicios de pago**.
- Prohíben usarlo en apps dirigidas a menores de 18 años **o a las que sea probable que accedan**, y para dar consejo médico.
- Dicen que es para uso profesional o empresarial, "not for consumer use". No está claro cómo afecta a una app para jugadores: **hay que aclararlo antes del piloto**.
- **Corrección de lo que decían nuestros documentos:** en el EEE, a la capa gratuita se le aplican las condiciones de datos de la de pago, es decir, no usan lo enviado para mejorar sus productos. La capa de pago hace falta igualmente por el primer punto.

Es otro motivo para que el plan funcione sin IA y la IA sea un añadido sustituible.

## Normativa: ¿es un producto sanitario?
El considerando 19 del Reglamento (UE) 2017/745 excluye el software para "life-style and well-being", y la guía MDCG 2019-11 rev.1 dice que las apps de bienestar o fitness no se consideran software sanitario. Lo que cuenta es la **finalidad declarada**: no prometer que previene lesiones ni que trata enfermedades, tampoco en la publicidad. Esto es una lectura técnica, no asesoramiento legal. No se ha revisado el Reglamento de IA.

## Limpieza menor
- Los nombres de los días están escritos en tres sitios (`formulario.py`, `verificacion.py` y `formulario.html`).
- `modelos.py` conserva el comentario sin rellenar de los límites del peso.
- El servidor rechaza "70,5" con coma. Decidir si se acepta.
- Al conectar el catálogo, borrar de `ia.py` lo que deje de usarse (prompt de menús y reintentos por macros) con sus tests. Está en git.

## Fuentes
- OWASP, FastAPI Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/FastAPI_Security_Cheat_Sheet.html
- FastAPI, Bigger Applications: https://fastapi.tiangolo.com/tutorial/bigger-applications/
- uv, de pip a un proyecto con lockfile: https://docs.astral.sh/uv/guides/migration/pip-to-project/
- Condiciones de la API de Gemini: https://ai.google.dev/gemini-api/terms
- Reglamento (UE) 2017/745: https://eur-lex.europa.eu/eli/reg/2017/745/oj/eng
- MDCG 2019-11 rev.1: https://health.ec.europa.eu/document/download/b45335c5-1679-4c71-a91c-fc7a4d37f12b_en
- AEPD, datos de salud: https://www.aepd.es/areas-de-actuacion/salud/tus-derechos-en-relacion-con-tus-datos-de-salud
- AEPD, cuándo hace falta una EIPD: https://www.aepd.es/preguntas-frecuentes/2-tus-obligaciones-como-responsable-del-tratamiento/10-evaluacion-de-impacto/FAQ-0226-en-que-supuestos-es-necesario-realizar-una-evaluacion-de-impacto
