# Para añadir al dossier del dietista (borrador del 2026-12-17)

Decisiones nuevas que el dietista-nutricionista tiene que validar. Mismo formato que la hoja de validación (Sí / Cambiar / No). Numeración provisional a partir de V28. El dossier está en Claude Docs (enlace en `estado.md`). **Pásalo tú cuando lo hayas revisado.**

## Horario de las comidas (`app/horario.py`)

| # | Decisión | Fuente | Pregunta |
|---|---|---|---|
| V28 | Comida previa al partido entre 3 y 4 h antes. Si no cabe, lo más cerca posible, y nunca en la última hora antes | UEFA 2021 (3–4 h); ACSM 2016 (1–4 h) | ¿Vale el mínimo de 1 h? ¿Debería ser más ligera si queda a menos de 3 h? |
| V29 | Comida de recuperación en las 2 h siguientes al partido y a las sesiones **fuertes** (no a las medias ni a las suaves) | ACSM 2016; NATA 2017 | ¿También tras las sesiones medias largas? |
| V30 | Antes de los **entrenos** no se exige comida previa: la comida puede quedar justo antes (p. ej., 13:15 con pista a las 13:30) | Ninguna guía da cifra para entrenos | ¿Se aplica también 1 h mínima antes de un entreno? |
| V31 | Franjas de cada comida: desayuno 7:30–10:30, comida 13:00–15:30, merienda 16:30–19:00 y cena 20:00–23:00 (hasta 23:45 tras un partido de noche). Al menos 2 h entre comidas principales | Decisión de diseño (horarios españoles) | ¿Razonables para un jugador amateur? |
| V32 | Si un día pesado no tiene hueco libre para un tentempié extra, se toma junto a una comida principal | Decisión de diseño | ¿Mejor así, o mejor menos hidratos ese día? |

## Catálogo y raciones

| # | Decisión | Fuente | Pregunta |
|---|---|---|---|
| V33 | Las cantidades de arroz, pasta, patata, carnes, pescado, huevo y verdura cocinada se dan **en cocinado**; la web lo indica ("peso cocinado"). No se da el equivalente en crudo | CIQUAL da valores del alimento cocinado | ¿Hace falta dar también el peso en crudo? Si es así, ¿con qué factores de cocción? |
| V34 | Revisar los 10 platos, las raciones de base, los mínimos de proteína por plato (p. ej., 100 g de pollo, 130 g de merluza) y los límites de ajuste (de 0,5 a 1,4 veces la ración) | Propuesta propia | (Pendiente del 2026-12-12) |

## Cambio de ingredientes (`app/datos/sustitutos.json`)

| # | Decisión | Fuente | Pregunta |
|---|---|---|---|
| V35 | Cada alimento solo se cambia por otro **del mismo grupo** (hidrato por hidrato, proteína por proteína…), según una lista cerrada | Propuesta propia | ¿Está bien la lista? (ver abajo) |
| V36 | Al cambiar, se conserva el macro principal del grupo: los mismos gramos de hidratos (si es un hidrato), de proteína (proteína) o de grasa (grasa). En verdura, fruta, lácteo y dulce, los mismos gramos | Propuesta propia | ¿Es el criterio adecuado? (p. ej., merluza por pollo: más gramos de merluza para la misma proteína) |

Lista actual: avena ↔ copos de maíz · arroz → macarrones, patata · macarrones → arroz · patata → arroz, macarrones · jamón ↔ pavo · pollo → ternera, merluza · ternera → pollo · merluza → pollo · huevos revueltos → jamón, pavo · leche ↔ yogur · lechuga → tomate · pimiento → tomate · cebolla → pimiento · guisantes → pimiento · naranja → manzana, plátano · manzana → naranja, plátano · plátano → manzana, naranja · zumo de naranja → naranja · dátiles → plátano · aguacate → aceite de oliva · miel ↔ mermelada.

Sin sustituto (el plato se descarta si se quitan): pan, tomate, tomate triturado, aceite de oliva, nueces, queso, atún, tortilla, arroz con leche.

## Calculadora de pesaje (`app/pesaje.py`)

| # | Decisión | Fuente | Pregunta |
|---|---|---|---|
| V37 | Sudor = peso perdido + lo bebido (1 kg = 1 L). Perder menos del 2 % → dentro de la referencia; 2 % o más → beber algo más; terminar pesando más → beber según la sed | ACSM 2016; NATA 2017 (grado A) | ¿Valen para amateurs? |
| V38 | Reponer el 125–150 % de lo perdido, con algo salado | ACSM 2016 | — |
| V39 | Con más de 1,2 L/h de sudor o sesiones de más de 2 h, se menciona una bebida con sodio, sin cifra de sodio | ACSM 2016; NATA 2017 | ¿Conviene mencionarla? ¿Con alguna cifra? |
| V40 | La calculadora pasa por el mismo filtro de seguridad que el plan (menores, alergias, condiciones médicas y TCA), aunque no genera un plan de comidas | Decisión de diseño (falla cerrado) | ¿Hace falta, o se puede quitar? |
