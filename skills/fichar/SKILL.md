---
name: fichar
description: Usar cuando el usuario quiere convertir un problema en una ficha lista para cargar en la ticketera del workspace dcac-ia-context — todavía no hay T#####, hay un bug que apareció, una deuda técnica que duele o un PRD nuevo, y hace falta investigarlo, proponer soluciones, elegir una, dibujarla en un artifact y dejar escrita la idea con sus criterios de aceptación. Triggers — "fichemos este bug", "armá la ficha de esto", "quiero un ticket de esto pero todavía no lo cargué", "tengo un PRD nuevo", "esto hay que ticketearlo". Deja la ficha en el cerebro, en el índice de tickets y en la cola de pendientes; el T##### lo da la ticketera y después se bautiza. NO resuelve el ticket (eso es resolver-ticket), NO implementa.
---

# Fichar

De un problema a una **ficha**: un markdown corto —la idea, el enlace a la ficha completa y
los criterios de aceptación— con un artifact que explica el problema en detalle y el
material de la investigación guardado al lado. La ficha es lo que después se carga en la
ticketera; cuando vuelve con su `T#####`, se bautiza y su texto es la `spec.md` con la que
arranca `clarabella:resolver-ticket`.

**Clarabella no carga nada en la ticketera**: no tiene acceso. Entrega la ficha y el
artifact; cargarlos es del usuario.

## Paso 0 — Tipo, proyecto y lugar

**El tipo** manda la investigación. Si el pedido no lo deja claro, preguntá con
`AskUserQuestion`:

| Tipo | Cuándo | Protocolo |
|------|--------|-----------|
| `bug` | algo funciona mal o dejó de funcionar | `clarabella:fichar-bug` |
| `deuda-tecnica` | duele mantenerlo, migrar algo, sacarse un parche de encima | pendiente de escribir: avisá que el protocolo todavía no está y hacé la investigación con los pasos comunes de abajo |
| `desarrollo` | hay un PRD, o algo que entró por la ventana y no estaba en él | `clarabella:fichar-desarrollo`, en modo `proyecto` (todos los tickets del PRD) o `continuación` (una parte, o lo que entró por la ventana). De acá salen **varias** fichas y su PERT |

**El proyecto** no se pregunta: lo resuelve el cerebro contra su catálogo. Pasale el nombre
**como lo dijo el usuario**, o el slug que devolvió `resolver-nombre`; un nombre a medias
puede resolver por contenido y caer en `_sin-clasificar`.

**Pero el stock sí se pregunta cuando no coinciden.** Si la funcionalidad que se ficha tiene
proyecto propio en el catálogo y el desarrollo —el índice numerado, las fichas vigentes— vive
en el stock de otro proyecto, preguntá con `AskUserQuestion` en cuál va. Pasó con Mi
Actividad: resuelve exacto a `mi-actividad`, pero US8, E14 y la numeración `E##` están en
`psp-migracion-agropagos`, y una ficha en el stock equivocado no entra en su PERT ni en su
índice.

**La raíz del cerebro:** `$CEREBRO_RAIZ`, o `~/projects/portfolio`. Si no hay cerebro,
**frená y decilo**: una ficha sin dónde archivarse se pierde, y no se escribe en un
`proyectos/` relativo al directorio actual.

```bash
~/projects/portfolio/bin/cerebro ubicar --proyecto "<lo que nombró el usuario>"
```

Devuelve la `carpeta` del proyecto y la `certeza`. Si la certeza es `ambigua` o
`desconocida`, el material va a `_sin-clasificar` y queda una entrada en la bandeja:
decilo y seguí, no frenes.

**Las fichas viven en `tickets/` de esa carpeta**, al lado de su índice:

```
<carpeta del proyecto>/tickets/
├── README.md         ← el índice: por área, con estimación, dependencias y origen
├── <slug>.md         ← la ficha (con E## adelante si el proyecto numera su stock)
└── <slug>/           ← el material de la investigación de esa ficha
    ├── problema.md       ← paso 1
    ├── adjuntos/         ← paso 1 (fotos, videos, exports; los pesados no al repo)
    ├── antecedentes.md   ← paso 2
    ├── reproduccion.md   ← paso 3, en un bug
    └── soluciones/
        ├── S1/solucion.md  S2/solucion.md  S3/solucion.md   ← paso 4
        └── critica.md    ← paso 5
```

**La numeración.** Si el `README.md` de `tickets/` numera su stock con `E##`, tomá el
próximo libre y el archivo es `E##-<slug>.md`; un `E##` sin calificar es de esa carpeta, y
una dependencia de otro proyecto se nombra con el proyecto ("E14 de permisos PSP"). Si el
proyecto no numera, la ficha es `<slug>.md` a secas. El `T#####` **no se inventa nunca**.

## Paso 1 — El problema, como lo trae el usuario

`problema.md`: qué pasa, a quién le pasa, desde cuándo, qué se espera en su lugar, y qué
adjuntó. Lo multimedia va a `adjuntos/` y queda nombrado en el markdown; lo que pesa queda
fuera del repo y se referencia.

**Dato sensible:** importes de operaciones reales, números de cuenta, CBU y CVU no se
archivan. Va la referencia a dónde viven ("el importe está en la operación tal").

## Paso 2 — Antecedentes: ¿esto ya se intentó?

Antes de que piense nadie:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/antecedentes.py --proyecto "<texto>" \
  --termino <palabra> --termino <palabra> > <material>/antecedentes.md
```

Los términos son los del problema (el endpoint, la tabla, el módulo, el síntoma). El
script trae el estado del proyecto, los pendientes sin cerrar, los tickets ya archivados,
las coincidencias con archivo y línea, los artifacts y los proyectos relacionados.

**Gate.** Si aparece un ticket previo del mismo problema, una ficha que ya lo trata o un
pendiente abierto que lo nombra, **decíselo al usuario antes de seguir** y preguntá si esto
es otra cosa, una reincidencia o la continuación de aquello. Fichar dos veces el mismo
problema es el error que esta etapa existe para evitar.

Leé además el índice de `tickets/` (ahí está qué se paró, qué quedó superado y por qué) y
completá a mano lo que el script no ve: código, `docs/` de los microservicios y el
`decisiones.md` del proyecto.

## Paso 3 — La investigación del tipo

Seguí el protocolo de la tabla del paso 0. De acá sale el hecho sobre el que van a trabajar
los solucionadores: en un bug, `reproduccion.md` con la secuencia real.

**En desarrollo la rama es más larga y se desvía**: `fichar-desarrollo` corre sus nueve
pasos —funcionalidades, diagramas, arquitectura, el corte en fichas y el PERT, con una
crítica después de cada etapa— y vuelve acá en el paso 6 con **varias** fichas y el PERT
para el artifact. Los pasos 4 y 5 de abajo (tres soluciones y crítica) son para un problema
con una sola solución por elegir: en un desarrollo, lo que se elige es el corte.

## Paso 4 — Tres soluciones en paralelo, sin verse

Tres `clarabella:solucionador` **en el mismo mensaje**, cada uno con su carpeta y sin la
ruta de los otros:

```
Agent(subagent_type: "clarabella:solucionador", description: "Solución S1 {slug}",
      prompt: "Carpeta del material: {material}. Escribí tu propuesta en
               soluciones/S1/solucion.md. Leé problema.md, antecedentes.md y
               reproduccion.md si existe. No busques ni nombres otras soluciones.")
```

Ídem S2 y S3. No les sugieras enfoques ni les repartas estrategias: si los sesgás, la
comparación deja de medir nada.

## Paso 5 — La crítica, y la elección es del usuario

Un `clarabella:critico` con las tres: puntúa con la rúbrica (proporción, superficie,
riesgo, tiempo, reversibilidad, causa) y recomienda. Presentale al usuario la tabla, la
recomendación en tres líneas y los puntos que quedaron abiertos. **El que elige es él**, y
puede elegir la que el crítico descartó.

## Paso 6 — El artifact, con índice

La ficha completa —el detalle que no entra en el markdown— va a un artifact: una página que
explique el problema y la solución elegida **sin leer nada más**. HTML autocontenido, con
índice de anclas arriba y una ancla por ficha (`#E01`, `#E02`…). Si la sesión tiene las skills
de diseño y diagramado de artifacts, cargalas antes de escribir la página.

**Los diagramas van dentro del artifact, en bloques mermaid** (`<pre class="mermaid">`): los
artifacts los renderizan de forma nativa, sin librería ni CDN. Lo que mermaid no puede dibujar
va en SVG inline.

**Gate: si el material tiene diagramas y el artifact no los tiene, el artifact está
incompleto.** El artifact es el único lugar donde el usuario los va a leer: un `diagramas.md`
en la carpeta no es entregable. Antes de publicar, contá los diagramas del material y contá
los del artifact; si no coinciden, decí cuál falta y por qué.

Qué lleva cada ficha dentro del artifact: el síntoma como lo reportaron, el estado del
código hoy (con `archivo:línea`), la secuencia (en un bug, la de `reproduccion.md`, con el
salto que se parte marcado), el alcance, el contrato, los tests a tocar, los riesgos y los
datos de prueba.

**Si el proyecto ya tiene un artifact de fichas, se le agrega una sección y una ancla**, no
se arma otro: `cerebro contexto <slug>` lista los artifacts registrados. Publicalo, guardá
la copia en `<material>/artifact.html` y registralo:

```bash
~/projects/portfolio/bin/cerebro artifact-registrar <slug> \
  --url "<url>" --titulo "<título>" --descripcion "<una línea>"
```

## Paso 7 — La ficha

`tickets/<slug>.md`, corto a propósito: la idea, el enlace a la ficha completa y los
criterios. El detalle está en el artifact y en el material.

**Y "corto" se mide.** Antes de escribirla, mirá el largo de dos fichas del mismo índice y
escribí en esa escala: en el stock de agropagos van de **22 a 32 líneas**. Si la tuya pasa de
unas 35, lo que sobra no es la ficha: es detalle que va al artifact. Los criterios no se
recortan —son lo que hace cargable el ticket—, se recorta la prosa: el origen de tres líneas,
la explicación de la estimación, el alcance de dos párrafos, los riesgos contados dos veces.
Una ficha que no entra en una pantalla tampoco entra en la ticketera.

```markdown
# <E## — ><título>

**Repos (branch base):** `<repo>` (`<branch>`) · Área **Back | Front | Integración**
**Depende de:** <ficha o ticket, o —> · **Coordinar con:** <si toca algo que otro toca>
**Estimación propuesta:** <n> días — propuesta mía, no acordada con el equipo
**Origen:** <quién lo pidió o lo notó y cuándo; si fijó una regla, la cita textual>
**Verificado contra:** `<repo>` `<branch>` (`<commit>`, <fecha>)<, y consultas de solo lectura a <base>>
**Ficha completa:** <url del artifact>#<ancla> — <qué contiene>
**Sin número de ticketera todavía.**

## Idea
<qué queda cierto cuando esto se termine, en dos o tres líneas>

## Criterios de aceptación
- [ ] **CA1** — <observable, en comportamiento>
- [ ] **CA2** — …

## Alcance
**Entra:** … · **No entra:** …
```

La línea `**Sin número de ticketera todavía.**` es textual: el bautizo la busca para
reemplazarla por el número. Si el ticket ya tiene número cuando se escribe la ficha, va
`**Ticket:** T#####` en su lugar.

Los `CA#` se numeran acá y los reusa todo el flujo posterior (`Cubre:` en el plan, columna
`Criterio` en los tests, `trazabilidad.py`). Que sean observables: lo que no se puede
testear no es criterio. **La estimación es una propuesta**, y la ficha lo dice así.

## Paso 7.1 — El índice de `tickets/`

El `README.md` de `tickets/` es el tablero del stock: agrupa por área, y por fila lleva la
ficha con su enlace, los repos, la estimación y el origen. Agregá la ficha nueva en su
grupo, sumala al total si el índice lo lleva, y si no hay índice todavía, creálo con los
grupos que haya.

Cuando una ficha cambia de estado, **se anota con fecha y no se borra**: queda en la
carpeta como origen, con la nota arriba (superada por tal ticket, parada tal día y por qué,
sin número porque se unió con otra). Las decisiones que quedaron abiertas y lo que falta
verificar contra base o infra van en sus secciones del índice, no sueltas en la ficha.

## Paso 8 — A la cola, y el bautizo

```bash
~/projects/portfolio/bin/cerebro pendiente-agregar <slug> \
  --texto "Ficha <E##|slug> lista para cargar en la ticketera: <título>"
```

Cuando el usuario trae el `T#####`:

```bash
~/projects/portfolio/bin/cerebro bautizar <slug> \
  --ficha <archivo.md> --ticket T##### --tipo desarrollo|soporte
```

Crea `<tipo>/T#####-<slug>/`, copia la ficha como su `spec.md`, muda el material a
`investigacion/` y reemplaza la línea de "sin número" por `**Ticket:** T#####`. La ficha se
queda en `tickets/`: es el origen. Después, a mano: anotá el número en el índice y marcá el
pendiente con `pendiente-estado <slug> <orden> en-curso`. Desde esa carpeta arranca
`clarabella:resolver-ticket` en el paso 0, con la spec ya escrita.

## Si hay que commitear el cerebro

El cerebro es un repo **compartido con otras sesiones**, que suelen dejar cosas a medio
escribir y a veces staged. Commiteá siempre con rutas —`git commit -F <archivo> -- <rutas>`—
y nunca a secas: un `git commit` sin rutas se lleva lo que haya en el índice, sea de quien
sea. Después de commitear, verificá con `git show --name-only` que no entró nada ajeno, y
decí en el informe qué quedó sin commitear de otras sesiones.

## Errores comunes

- **Fichar sin mirar antecedentes ni el índice** → es el paso que evita el ticket repetido.
- **Inventar un `T#####`** → el número lo da la ticketera; hasta entonces, `E##` o el slug.
- **Sesgar a los solucionadores** → tres propuestas iguales no se comparan.
- **Decidir por el usuario** → el crítico recomienda; elige él.
- **Una ficha larga** → el detalle va al artifact; la ficha es idea, criterios y alcance. Si no
  entra en una pantalla, no entra en la ticketera: medila contra las del mismo índice antes de
  darla por escrita.
- **Criterios no observables** ("que quede más prolijo") → no se pueden testear.
- **Dar la estimación como acordada** → es una propuesta, y se escribe así.
- **Borrar una ficha que quedó superada** → se anota con fecha y se queda como origen.
- **Archivar un importe, un CBU o un CVU** → la referencia, nunca el dato.
- **Esperar que Clarabella cargue el ticket** → no tiene acceso a la ticketera.
- **Una ficha del lote que ya existía y ya tenía número** → antes de pedirle al usuario que la
  cargue, buscá su `T#####` en el índice, en los pendientes y en el material del proyecto. Si
  el índice no lo registra pero un pendiente sí, el índice miente: pasó, y salió un ticket
  duplicado.
- **`git commit` sin rutas en el cerebro** → se lleva lo que otra sesión dejó en el índice.
