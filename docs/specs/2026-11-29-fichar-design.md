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
| `skills/fichar-desarrollo` | Los nueve pasos, en modo `proyecto` (el PRD entero) o `continuación` (lo que entró por la ventana) |
| `agents/analista` (sonnet · alto) | Las funcionalidades que pide la fuente, con variantes y dudas |
| `agents/diagramador` (sonnet · alto) | Secuencia por funcionalidad y el flujo del happy path |
| `agents/arquitecto` (opus · alto) | Nombres propios, qué existe, qué crear, el contrato |
| `agents/contraste` (sonnet · alto) | La crítica de una pasada, en tres modos |
| `scripts/pert.py` | Orden por capas, camino crítico, externas, ciclos y faltantes |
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

## Iteración 1

Las piezas comunes y la rama `bug`, completas (0.9.0).

## Iteración 2 — desarrollo, desde un PRD (0.10.0)

Implementada. Los nueve pasos quedaron como los pidió Marcos, con una crítica después de
cada etapa generativa: funcionalidades (Analista) → crítica → diagramas (Diagramador) →
arquitectura (Arquitecto, opus) → crítica → corte en fichas y PERT (en la sesión, con el
usuario) → crítica → primera iteración.

Lo que se decidió al escribirla:

- **Dos modos, no uno.** Decisión de Marcos: `proyecto` saca todos los tickets de un PRD;
  `continuación` ficha una parte de un desarrollo ya arrancado, o algo que entró por la
  ventana y no estaba en el PRD original —como Destinatarios en PSP—. Cambian la fuente, la
  crítica de las funcionalidades (encaje con el stock vigente), el alcance del PERT y el
  cierre. Un proyecto pasa por los dos: el PRD se ficha una vez, y después cada cosa que
  entra por la ventana va en modo `continuación`.
- **En `continuación` la fuente es el pedido más el stock.** El `Origen:` de la ficha —quién
  lo pidió y cuándo, con sus palabras— es lo único que justifica una ficha que no está en el
  PRD. Y el PERT no es del lote nuevo: es del stock vigente con lo entregado marcado
  `--hecha`, porque lo que importa es dónde entra lo nuevo y si corre el camino crítico.
  Una ficha parada no es una ficha hecha: sigue pendiente y bloquea.
- **El corte en fichas es decisión del usuario, y tiene dos precedentes suyos**: por área
  (US2, US7) y una ficha que cubre back e integración (US5, US10, decisión del 24-11). La
  skill los muestra y pregunta. La única regla que no se negocia: una ficha es algo que se
  puede probar solo.
- **El PERT es un script nuevo, `pert.py`, y no `contratos.py`.** `contratos.py` necesita
  carpetas `T#####` con `plan.md` y da orden, no duración. `pert.py` lee el encabezado de
  las fichas (`Depende de`, `Estimación propuesta`, área, repos), ordena por capas, calcula
  el camino crítico, separa las dependencias externas de las que coordinan sin bloquear, y
  detecta ciclos y dependencias que faltan. Las dependencias salen del contrato que declara
  el Arquitecto: el que consume depende del que expone.
- **Un solo crítico con tres modos** (`contraste`) en vez de tres agentes: la checklist
  cambia, el oficio no.

## Lo que corrigió la primera corrida real (logos de Mi Actividad PSP, 2026-11-30)

- **`ubicar` con el slug caía en `_sin-clasificar`.** `catalogo.resolver` del cerebro
  comparaba nombre, alias y contenido, nunca el slug, así que pasarle
  `psp-migracion-agropagos` resolvía ambiguo contra `psp`. Arreglado en el cerebro: un slug
  exacto resuelve `exacta`.
- **El stock no siempre es el proyecto que resuelve.** Mi Actividad tiene proyecto propio en
  el catálogo, pero su desarrollo vive en el stock de agropagos. `fichar` ahora pregunta
  cuando no coinciden.
- **Un documento largo se comía los antecedentes.** `antecedentes.py` tenía tope global pero
  no por archivo: las 18 coincidencias salieron todas del mismo análisis viejo. Entra
  `--por-archivo` (3 por defecto).
- **Cuando el pedido ES una pregunta de investigación**, la indagación del mecanismo en el
  código puede arrancar en paralelo al Analista en vez de esperar al paso 5: no depende de
  las funcionalidades y es lo que el usuario pidió saber.

## Iteración 3 — deuda técnica

1. Identificar el punto de dolor, los actores que participan, y entender qué hacer y por qué.
2. Con los actores, los diagramas de secuencia y de flujo que necesita el artifact.
3. Tres soluciones en paralelo (ya está).
4. Crítica (ya está).

Lo que hay que escribir: cómo se nombra el dolor (de dónde sale: un pendiente del proyecto,
un `npm audit`, una regla que se repite, un parche que ya se tocó tres veces), y cómo se
levantan los actores de un flujo que todavía no tiene reproducción.

## Lo que queda afuera a propósito

- Cargar el ticket en la ticketera: Clarabella no tiene acceso.
- La numeración `E##` automática entre proyectos: la ficha la toma del índice del proyecto,
  y una dependencia de otro proyecto se nombra con el proyecto.
- Tocar `resolver-ticket` ni `resolver-proyecto`: reciben la `spec.md` como siempre.
