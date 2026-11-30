---
name: fichar-desarrollo
description: Usar cuando la ficha que se está armando es de desarrollo en el workspace dcac-ia-context — hay un PRD nuevo, o un desarrollo previo que se continúa, y de ahí tienen que salir varias fichas con sus diagramas y su orden. El protocolo del paso 3 de fichar para desarrollo: funcionalidades desde la fuente, crítica contra la fuente, diagramas de secuencia por funcionalidad con sus variantes, cruce con la infraestructura real, crítica de la arquitectura, el corte en fichas con su PERT de dependencias y camino crítico, crítica del PERT y la primera iteración. Triggers — "tengo un PRD nuevo", "fichemos esta épica", "esto continúa el desarrollo de X", paso 3 de fichar con tipo desarrollo. NO implementa, NO reemplaza el plan del ticket.
---

# Fichar un desarrollo

De un PRD —o de un desarrollo que sigue— a varias fichas con su orden. Es la rama más larga
de `clarabella:fichar` porque lo que sale no es una ficha sino un lote, y el valor está en
que el corte y el orden estén criticados **antes** de que alguien escriba código.

Corre dentro de `clarabella:fichar` (paso 3), con la ficha ubicada y `antecedentes.md` ya
escrito. Todo lo que se escribe acá va a la carpeta de material (`tickets/<slug>/`).

**Buscamos eficiencia, no velocidad.** Cada crítica es una pasada de un agente nuevo que no
escribió lo que revisa; si una devuelve hallazgos graves, se corrige y se vuelve a pasar,
no se sigue de largo.

## 1 — La fuente

Dos formas, y cambian de dónde sale todo lo demás:

| Fuente | Cómo se consigue |
|--------|------------------|
| **Un PRD** | El usuario lo trae. Archivalo en la categoría `prd` del proyecto: `cerebro ubicar --proyecto "<texto>" --tipo prd --ticket <AAAA-MM-DD> --nombre <slug>`, y nombralo en el material |
| **Un desarrollo previo** | Las fichas y tickets ya archivados que esto continúa: el `README.md` de `tickets/`, las fichas que nombra, los `resumen.md` y `cronica.md` de los tickets cerrados. `antecedentes.md` ya los lista |

Preguntale al usuario qué más es fuente (un anexo, un hilo de decisiones, un diseño) y qué
**no** lo es. Si no hay PRD ni desarrollo previo que nombrar, esto no es un desarrollo para
fichar: es una idea, y lo que falta es la fuente.

## 2 — Las funcionalidades

Un `clarabella:analista`:

```
Agent(subagent_type: "clarabella:analista", description: "Funcionalidades {slug}",
      prompt: "Carpeta del material: {material}. Fuente: {rutas o URLs}, y nada más como
               fuente. Escribí funcionalidades.md con F1…Fn, sus variantes y las dudas D#.")
```

## 3 — Crítica de las funcionalidades contra la fuente

Un `clarabella:contraste` en modo `funcionalidades`. Con sus hallazgos:

- **Graves** → se corrigen antes de seguir (el Analista no se retoma: va uno nuevo con los
  hallazgos, como hace `revisar-ticket`).
- Las **dudas `D#`** van primero al `clarabella:baqueano`, que contesta desde las fuentes lo
  que ya está decidido; lo que queda es decisión del usuario y se le lleva **todo junto, en
  una ronda**, con una propuesta por defecto cada una.

Sin las dudas cerradas no se dibuja: un diagrama sobre una duda abierta se dibuja dos veces.

## 4 — Los diagramas, por funcionalidad

Un `clarabella:diagramador`: por funcionalidad, secuencia con el éxito y una rama por cada
variante de error, más un flujo con el happy path. Actores genéricos, como los nombra la
fuente — los nombres propios son del paso siguiente.

## 5 — El cruce con la infraestructura

Un `clarabella:arquitecto` (opus): cada actor genérico pasa a ser `ms-psp`,
`apigateway-psp`, `dcp-frontend`, un módulo, una tabla; marca qué ya existe, qué hay que
crear y qué migración hace falta; y declara el **contrato** de cada funcionalidad (expone /
consume), que es de donde van a salir las dependencias del lote.

Los `docs/` de cada microservicio van primero: están para esto.

## 6 — Crítica de la arquitectura y los diagramas

Un `clarabella:contraste` en modo `arquitectura`. Lo que más aparece acá, y por eso se
critica: nombres propios que no existen, cosas "a crear" que ya estaban hechas y sin usar, y
contratos que no cierran.

## 7 — El corte en fichas y el PERT

El corte lo hacés en la sesión, con el usuario, porque es **su decisión** y tiene dos
precedentes suyos, distintos a propósito:

| Corte | Cuándo lo usó | Qué deja |
|-------|---------------|----------|
| **Por área** | US2 y US7 | una ficha de back y otra de front, cada una con su deploy |
| **Una ficha que cubre back e integración** | US5 y US10 (decisión del 24-11) | una sola ficha por pantalla, con sus dos partes |

Preguntá con `AskUserQuestion` cuál va, mostrando los dos. La regla que no se negocia:
**una ficha es algo que se puede probar solo**. Si una parte no se puede probar sin la otra,
son una ficha con dos partes, no dos fichas.

Escribí las fichas propuestas (formato del paso 7 de `clarabella:fichar`, con `E##` del
índice del proyecto) y corré el PERT:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/pert.py <material>/fichas/*.md --mermaid \
  > <material>/pert.md
```

Sale el orden por capas, el camino crítico, el total secuencial, las dependencias externas,
lo que falta coordinar y el mermaid del PERT. **Las dependencias las lee del `Depende de:`
de cada ficha**, y esas salen del contrato del paso 5: el que consume depende del que
expone. Si el script devuelve `CICLO` o `FALTAN`, está mal el corte o está mal el contrato:
se arregla antes de la crítica.

## 8 — Crítica del PERT

Un `clarabella:contraste` en modo `pert`. Lo que busca, y es lo que más cuesta ver solo: una
dependencia que en realidad no bloquea (solo ordena el trabajo), una que falta porque
alguien consume antes de que exista, una ficha que no se puede probar sola, y un camino
crítico que se acorta partiendo algo.

Con los hallazgos, el corte se ajusta y el PERT se vuelve a correr.

## 9 — La primera iteración

Presentale al usuario, en la sesión:

1. **El lote:** la tabla de `pert.md` —ficha, área, repos, días, depende de— con el total
   secuencial y el camino crítico.
2. **La primera iteración:** la primera capa del orden, que es lo que puede arrancar ya, y
   por qué el resto espera.
3. **Lo que bloquea desde afuera:** las dependencias externas, con quién hay que hablar.
4. **Lo que quedó abierto:** las decisiones que ni la fuente ni él cerraron todavía.

El usuario aprueba, recorta o cambia el corte. Con eso, volvé a `clarabella:fichar`: el
artifact (paso 6) con una ancla por ficha **más el PERT**, las fichas en `tickets/` (paso 7),
sus filas en el índice (paso 7.1) y la cola (paso 8). Cada ficha va a la ticketera por
separado y vuelve con su `T#####`, y ahí se bautiza.

## Errores comunes

- **Arrancar sin fuente** → sin PRD ni desarrollo previo que citar, no hay qué fichar.
- **Diagramar con dudas abiertas** → se dibuja dos veces.
- **Poner nombres propios antes del paso 5** → se inventan microservicios.
- **Cortar por área sin preguntar** → es decisión del usuario y tiene dos precedentes.
- **Una ficha que no se puede probar sola** → es una parte, no una ficha.
- **Dependencias de comodidad** → ordenan el trabajo pero alargan el camino crítico al dope.
- **Seguir de largo con hallazgos graves** → se corrige con un agente nuevo y se vuelve a pasar.
- **Un PERT sin estimaciones** → sin días no hay camino crítico; la estimación es una
  propuesta y la ficha lo dice así.
