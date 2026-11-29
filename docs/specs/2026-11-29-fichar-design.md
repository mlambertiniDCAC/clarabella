# Fichar: de un problema a una ficha — diseño

**Problema.** Clarabella arranca cuando el ticket ya existe: el paso 0 de `resolver-ticket`
toma el texto del ticket y lo guarda como `spec.md`. Todo lo de antes —decidir si es bug,
deuda o desarrollo, investigar, descartar que ya se haya intentado, dibujarlo, proponer
soluciones y elegir una, escribir la ficha y acordarse de cargarla— lo hace Marcos a mano,
y es donde se define si el ticket sirve.

**Objetivo.** Que esa etapa sea un flujo de Clarabella que termine en lo que el flujo
actual ya consume, sin tocar nada de lo que anda. La ficha que sale es la `spec.md` que
entra.

## Lo que ya existía y se reusa

- **La convención de fichas de Marcos**, en uso en el cerebro: la ficha es un `.md` en
  `tickets/` del proyecto (`E##-<slug>.md` donde el stock se numera, `<slug>.md` donde no),
  con `README.md` de índice —por área, con estimación, dependencias y origen—, el detalle en
  un artifact con una ancla por ficha (`#E01`), y la ficha corta: idea, enlace y criterios.
  Una ficha que queda superada o parada se anota con fecha y **no se borra**.
- **El cerebro**: `ubicar` da la carpeta del proyecto; `pendiente-agregar` / `pendiente-estado`
  son la cola; `artifact-registrar` / `artifacts-ultimos`, el registro de artifacts;
  `contexto` y `decisiones.md`, los antecedentes.
- **`leer-db`** para replicar un bug en solo lectura, **`escribano`** como control de la spec
  antes de arrancar, y el patrón de agentes que no se ven (generador de plan / de tests).

## Las piezas nuevas

| Pieza | Qué hace |
|---|---|
| `skills/fichar` | El flujo: tipo y lugar, problema, antecedentes, investigación por tipo, tres soluciones, crítica, artifact, ficha, índice, cola y bautizo |
| `skills/fichar-bug` | El protocolo del bug: contexto en una ronda, replicación, chequeo de que el síntoma sea el problema |
| `agents/rastreador` (sonnet · alto) | Replica contra la base en solo lectura y escribe la secuencia real |
| `agents/solucionador` (sonnet · alto) | Una propuesta completa, despachado tres veces en paralelo, sin saber de las otras |
| `agents/critico` (opus · alto) | Rúbrica fija y recomendación; no decide |
| `scripts/antecedentes.py` | Estado, pendientes sin cerrar, tickets archivados, coincidencias con archivo y línea, artifacts, relaciones |
| `cerebro bautizar` (repo del cerebro) | Con el `T#####`: crea la carpeta del ticket, copia la ficha como `spec.md`, muda el material a `investigacion/` y anota el número |

## Decisiones

- **La ficha no se mueve al bautizarse.** Se copia como `spec.md` y se queda en `tickets/`
  como origen, porque el índice la sigue nombrando y las referencias entre fichas también.
- **El `T#####` no se inventa nunca.** Hasta que la ticketera lo da, la ficha es `E##` o
  slug, y la línea `**Sin número de ticketera todavía.**` es textual: el bautizo la busca.
- **La rúbrica del crítico está escrita** (proporción, superficie, riesgo, tiempo,
  reversibilidad, causa) y la proporción manda: no se migra un microservicio por un log.
- **La elección es del usuario**, siempre; el crítico recomienda.
- **La estimación es una propuesta**, y la ficha lo dice así.
- **El material de la investigación va al repo del cerebro** (antecedentes, reproducción,
  las tres soluciones, la crítica), en la carpeta hermana de la ficha. Lo multimedia pesado
  queda afuera y se referencia.
- **`fichas.py` pasó a `resumen_juicio.py`**: "ficha" ahora quiere decir el pre-ticket, que
  es como lo llama Marcos. Lo que el Juez lee son `resumenes/`.

## Iteración 1 (esta)

Las piezas comunes y la rama `bug`, completas. Las otras dos ramas avisan que su protocolo
todavía no está escrito y caen en los pasos comunes.

## Iteración 2 — deuda técnica

1. Identificar el punto de dolor, los actores que participan, y entender qué hacer y por qué.
2. Con los actores, los diagramas de secuencia y de flujo que necesita el artifact.
3. Tres soluciones en paralelo (ya está).
4. Crítica (ya está).

Lo que hay que escribir: cómo se nombra el dolor (de dónde sale: un pendiente del proyecto,
un `npm audit`, una regla que se repite, un parche que ya se tocó tres veces), y cómo se
levantan los actores de un flujo que todavía no tiene reproducción.

## Iteración 3 — desarrollo, desde un PRD

1. Leer el PRD y la documentación anexa: obtener contexto.
2. Definir las funcionalidades principales.
3. Criticar las funcionalidades contra lo que el PRD pide.
4. Por funcionalidad, diagramas de secuencia con sus variantes de éxito y error, más un
   diagrama de flujo con el happy path, identificando actores.
5. Cruzar los diagramas con la infraestructura: los actores dejan de ser "API PSP" y pasan a
   ser microservicios y módulos concretos, leyendo los `docs/` de cada uno, y se ve qué hay
   que crear.
6. Criticar la arquitectura y los diagramas.
7. Presentar las fichas que se van a crear —varias— con un mapa PERT de dependencias.
8. Criticar el PERT.
9. Presentar la primera iteración con fichas.

Lo que hay que escribir: dónde vive el PRD (la categoría `prd` del cerebro ya existe), cómo
se corta una funcionalidad en fichas sin que se solapen, y el PERT: formato, de dónde salen
las dependencias (del contrato de cada ficha, como ya hace `contratos.py` con un lote) y
cómo se dibuja en el artifact. `contratos.py` ya da el orden de un lote por lo que cada
ticket expone y consume: el PERT de fichas debería salir de ahí y no de un criterio nuevo.

## Lo que queda afuera a propósito

- Cargar el ticket en la ticketera: Clarabella no tiene acceso.
- La numeración `E##` automática entre proyectos: la ficha la toma del índice del proyecto,
  y una dependencia de otro proyecto se nombra con el proyecto.
- Tocar `resolver-ticket` ni `resolver-proyecto`: reciben la `spec.md` como siempre.
