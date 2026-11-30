---
name: fichar-desarrollo
description: Usar cuando la ficha que se está armando es de desarrollo en el workspace dcac-ia-context, en dos modos — modo proyecto, cuando hay un PRD y hay que sacar de ahí todos los tickets del proyecto; y modo continuación, cuando hay que seguir una parte de un desarrollo ya arrancado o fichar algo que entró por la ventana y no estaba en el PRD original. De los dos salen funcionalidades, diagramas de secuencia por funcionalidad, el cruce con la infraestructura real, el corte en fichas y su PERT con camino crítico, con una crítica después de cada etapa. Triggers — "tengo un PRD nuevo", "fichemos esta épica", "esto continúa el desarrollo de X", "esto entró por la ventana", paso 3 de fichar con tipo desarrollo. NO implementa, NO reemplaza el plan del ticket.
---

# Fichar un desarrollo

De un PRD —o de un pedido que entró por la ventana— a fichas con su orden. Es la rama más
larga de `clarabella:fichar` porque lo que sale no es una ficha sino un lote, y el valor
está en que el corte y el orden estén criticados **antes** de que alguien escriba código.

Corre dentro de `clarabella:fichar` (paso 3), con la ficha ubicada y `antecedentes.md` ya
escrito. Todo lo que se escribe acá va a la carpeta de material (`tickets/<slug>/`).

**Buscamos eficiencia, no velocidad.** Cada crítica es una pasada de un agente nuevo que no
escribió lo que revisa; si una devuelve hallazgos graves, se corrige con otro agente nuevo y
se vuelve a pasar, no se sigue de largo.

## Paso 0 — Qué modo

| | **modo `proyecto`** | **modo `continuación`** |
|---|---|---|
| **Cuándo** | hay un PRD y de ahí salen todos los tickets del proyecto | hay que seguir una parte de un desarrollo ya arrancado, o fichar algo que entró por la ventana y no estaba en el PRD |
| **Fuente** | el PRD y sus anexos | el pedido (de quién y cuándo) más el desarrollo previo archivado |
| **La pregunta que lo define** | ¿está en el PRD y no se fichó nunca? | ¿está fuera del PRD, o es la parte que sigue de algo ya fichado? |
| **Qué sale** | el lote completo, con su PERT | una o pocas fichas, encajadas en el stock vigente, con el PERT recalculado |
| **El riesgo que se vigila** | dejar algo del PRD sin ficha | solapar una ficha que ya existe, o romper lo ya entregado |

Si no está claro, preguntá con `AskUserQuestion`. Un proyecto puede pasar por los dos: el
PRD se ficha una vez en modo `proyecto`, y después cada cosa que entra por la ventana va en
modo `continuación`.

## Paso 1 — La fuente

**En `proyecto`:** el PRD lo trae el usuario. Archivalo en la categoría `prd` del proyecto y
nombralo en el material:

```bash
~/projects/portfolio/bin/cerebro ubicar --proyecto "<texto>" \
  --tipo prd --ticket <AAAA-MM-DD> --nombre <slug>
```

**En `continuación`:** la fuente son dos cosas y las dos hacen falta.

1. **El pedido:** quién lo pidió o lo notó, cuándo, y con sus palabras. Eso es el `Origen:`
   de la ficha, y en este modo es lo único que justifica que exista: no está en el PRD. Si
   el pedido es tuyo —lo viste mirando el código o los datos—, se escribe así.
2. **El stock vigente:** el `README.md` de `tickets/`, las fichas que siguen abiertas, las
   que quedaron superadas o paradas y por qué, y los `resumen.md` de los tickets cerrados
   que tocan lo mismo. `antecedentes.md` ya los lista.

En los dos modos, preguntale al usuario qué más es fuente (un anexo, un diseño, un hilo de
decisiones) y **qué no lo es**. Si no hay ni PRD ni pedido con origen, esto no es un
desarrollo para fichar: es una idea, y lo que falta es la fuente.

## Paso 2 — Las funcionalidades

Un `clarabella:analista`:

```
Agent(subagent_type: "clarabella:analista", description: "Funcionalidades {slug}",
      prompt: "Carpeta del material: {material}. Modo: {proyecto|continuación}. Fuente:
               {rutas o URLs}, y nada más como fuente. Escribí funcionalidades.md con
               F1…Fn, sus variantes y las dudas D#.")
```

**En `continuación`**, pedile además la sección `## Encaje`: qué ficha vigente toca cada
funcionalidad, cuál queda superada, y qué de lo ya entregado cambia de comportamiento. Eso
es lo que después se critica.

## Paso 3 — Crítica de las funcionalidades contra la fuente

Un `clarabella:contraste` en modo `funcionalidades` (y decile el modo del fichaje, que suma
su propia checklist de encaje). Con los hallazgos:

- **Graves** → se corrigen antes de seguir, con un agente nuevo; el Analista no se retoma.
- Las **dudas `D#`** van primero al `clarabella:baqueano`, que contesta desde las fuentes lo
  que ya está decidido; lo que queda es decisión del usuario y se le lleva **todo junto, en
  una ronda**, con una propuesta por defecto cada una.

Sin las dudas cerradas no se dibuja: un diagrama sobre una duda abierta se dibuja dos veces.

## Paso 4 — Los diagramas, por funcionalidad

Un `clarabella:diagramador`: por funcionalidad, secuencia con el éxito y una rama por cada
variante de error, más un flujo con el happy path. Actores genéricos, como los nombra la
fuente — los nombres propios son del paso siguiente.

**Esta es la primera pasada de dos.** Lo que sale acá sirve para pensar y para que el
Arquitecto tenga qué cruzar, pero **no es lo que se publica**: el paso 5 les cambia los
actores, y el 6 y el 8 suelen cambiarles el mecanismo. La segunda pasada está en el paso 9.

## Paso 5 — El cruce con la infraestructura

Un `clarabella:arquitecto` (opus): cada actor genérico pasa a ser `ms-psp`,
`apigateway-psp`, `dcp-frontend`, un módulo, una tabla; marca qué ya existe, qué hay que
crear y qué migración hace falta; y declara el **contrato** de cada funcionalidad (expone /
consume), que es de donde van a salir las dependencias del lote.

Los `docs/` de cada microservicio van primero: están para esto.

**En `continuación`** hay un dato que vale doble: lo que el desarrollo previo dejó hecho y
sin usar. Pasa seguido —un endpoint que ya existe, un campo que ya viaja— y cambia el
tamaño de la ficha.

## Paso 6 — Crítica de la arquitectura y los diagramas

Un `clarabella:contraste` en modo `arquitectura`. Lo que más aparece acá, y por eso se
critica: nombres propios que no existen, cosas "a crear" que ya estaban hechas y sin usar, y
contratos que no cierran.

## Paso 7 — El corte en fichas y el PERT

El corte lo hacés en la sesión, con el usuario, porque es **su decisión** y tiene dos
precedentes suyos, distintos a propósito:

| Corte | Cuándo lo usó | Qué deja |
|-------|---------------|----------|
| **Por área** | US2 y US7 | una ficha de back y otra de front, cada una con su deploy |
| **Una ficha que cubre back e integración** | US5 y US10 (decisión del 24-11) | una sola ficha por pantalla, con sus dos partes |

Preguntá con `AskUserQuestion` cuál va, mostrando los dos. La regla que no se negocia:
**una ficha es algo que se puede probar solo**. Si una parte no se puede probar sin la otra,
son una ficha con dos partes, no dos fichas.

Escribí las fichas propuestas (formato del paso 7 de `clarabella:fichar`, con el `E##` que
siga en el índice del proyecto) en `<material>/fichas/` y corré el PERT:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/pert.py <material>/fichas/*.md --mermaid \
  > <material>/pert.md
```

**En `continuación` el PERT no es del lote nuevo: es del stock.** Pasale también las fichas
vigentes del proyecto, y marcá con `--hecha` las que ya se entregaron, que las saca del
trabajo pendiente pero deja satisfecho a quien dependía de ellas:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/pert.py \
  <carpeta del proyecto>/tickets/E*.md <material>/fichas/*.md \
  --hecha E03 --hecha E06 --mermaid > <material>/pert.md
```

Lo hecho, lo parado y lo superado sale del índice de `tickets/`, no de adivinar. Una ficha
parada no es una ficha hecha: sigue pendiente y bloquea, y el informe tiene que mostrarla.

Sale el orden por capas, el camino crítico, el total secuencial, las dependencias externas,
lo que hay que coordinar sin bloquear y el mermaid. **Las dependencias las lee del
`Depende de:` de cada ficha**, y esas salen del contrato del paso 5: el que consume depende
del que expone. Si devuelve `CICLO` o `FALTAN`, está mal el corte o está mal el contrato: se
arregla antes de la crítica.

## Paso 8 — Crítica del PERT

Un `clarabella:contraste` en modo `pert`. Lo que busca, y es lo que más cuesta ver solo: una
dependencia que en realidad no bloquea (solo ordena el trabajo), una que falta porque
alguien consume antes de que exista, una ficha que no se puede probar sola, y un camino
crítico que se acorta partiendo algo.

Con los hallazgos, el corte se ajusta y el PERT se vuelve a correr.

## Paso 9 — La primera iteración

Presentale al usuario, en la sesión:

1. **El lote:** la tabla de `pert.md` —ficha, área, repos, días, depende de— con el total
   secuencial y el camino crítico.
2. **Por dónde se arranca:** en `proyecto`, la primera capa del orden y por qué el resto
   espera. **En `continuación`**, en qué capa entra lo nuevo, qué se corre de lugar, si
   desplaza el camino crítico y qué ficha vigente queda superada.
3. **Lo que bloquea desde afuera:** las dependencias externas, con quién hay que hablar.
4. **Lo que quedó abierto:** las decisiones que ni la fuente ni él cerraron todavía.

El usuario aprueba, recorta o cambia el corte. Con eso:

**Primero, la segunda pasada de los diagramas.** Despachá de nuevo al Diagramador, con la
arquitectura y las decisiones ya cerradas, para que los dibuje **con nombres propios**: esa
pasada es la que va al artifact. Los del paso 4 quedan en el material como origen y no se
publican. Si entre el paso 4 y acá cambió el mecanismo —y casi siempre cambia—, publicar los
primeros es publicar un diseño que ya no existe.

Después volvé a `clarabella:fichar`: el artifact (paso 6) con una ancla por ficha, **los
diagramas de la segunda pasada** y el PERT, las fichas en `tickets/` (paso 7), sus filas en el
índice (paso 7.1) y la cola (paso 8). En `continuación`, la ficha que quedó superada se anota
con fecha y se queda: no se borra. Cada ficha va a la ticketera por separado y vuelve con su
`T#####`, y ahí se bautiza.

## Errores comunes

- **Arrancar sin fuente** → sin PRD, o sin un pedido con origen, no hay qué fichar.
- **En `continuación`, no escribir de dónde entró** → es lo único que justifica una ficha
  que no está en el PRD.
- **En `continuación`, hacer el PERT solo con lo nuevo** → el orden que importa es el del
  stock, con lo entregado marcado como hecho.
- **Tratar una ficha parada como hecha** → sigue pendiente y bloquea.
- **Diagramar con dudas abiertas** → se dibuja dos veces.
- **Publicar el artifact con el PERT y sin los diagramas** → el PERT dice en qué orden, no cómo
  funciona. Los diagramas son lo que el usuario abre para entender.
- **Dibujar una sola vez** → los del paso 4 son la primera pasada; los que se publican se
  rehacen después del paso 5, con nombres propios.
- **Poner nombres propios antes del paso 5** → se inventan microservicios.
- **Cortar por área sin preguntar** → es decisión del usuario y tiene dos precedentes.
- **Una ficha que no se puede probar sola** → es una parte, no una ficha.
- **Dependencias de comodidad** → ordenan el trabajo pero alargan el camino crítico al dope.
- **Seguir de largo con hallazgos graves** → se corrige con un agente nuevo y se vuelve a pasar.
- **Un PERT sin estimaciones** → sin días no hay camino crítico; la estimación es una
  propuesta y la ficha lo dice así.
