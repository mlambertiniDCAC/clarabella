---
name: fichar-bug
description: Usar cuando la ficha que se está armando es de un bug del workspace dcac-ia-context — el protocolo de investigación del paso 3 de fichar: pedirle al usuario el contexto que falta (casos, usuarios, entorno, fotos o video), replicarlo contra la base donde pasa en solo lectura, y dejar escrita la secuencia real (endpoint, microservicios, tablas) con el salto donde se parte. Triggers — "fichemos este bug", paso 3 de fichar con tipo bug. NO propone soluciones (eso es el paso 4 de fichar), NO toca la base para escribir, NO implementa el fix.
---

# Fichar un bug

Un bug fichado sin replicar es una hipótesis con formato de ticket. Este protocolo existe
para que las soluciones partan de un **hecho**: qué pasó, con qué datos y en qué orden.

Corre dentro de `clarabella:fichar` (paso 3), con la ficha ubicada y `antecedentes.md` ya
escrito. Todo lo que se escribe acá va a la carpeta de material de la ficha
(`tickets/<slug>/`), no a la ficha.

## 1 — Pedir el contexto que falta, todo junto

Una sola ronda con `AskUserQuestion` o una lista corta. Lo que hace falta y casi nunca
viene completo:

| Qué | Para qué |
|-----|----------|
| **Un caso concreto** | id de sociedad, de operación, de usuario: con qué replicar |
| **El entorno** | stage, producción, local: contra qué base se mira |
| **Los pasos** | qué hizo la persona, en qué pantalla o con qué request |
| **Qué esperaba** | el "debería" tiene que salir de algún lado: doc, contrato, criterio |
| **Desde cuándo** | si arrancó con un deploy, el changelog acota la búsqueda |
| **A quiénes** | uno, un rol, todos: cambia el tamaño del problema |
| **Multimedia** | foto de la pantalla, video, export del error, log |

Lo que traiga va a `adjuntos/` y queda nombrado en `problema.md`. Si falta el caso concreto
o el entorno, **decilo y esperá**: sin eso no hay replicación, y una ficha de bug sin
replicación se aclara como tal.

## 2 — Replicar y rastrear

Despachá un `clarabella:rastreador`:

```
Agent(subagent_type: "clarabella:rastreador", description: "Rastrear {slug}",
      prompt: "Carpeta del material: {material}. Bug: {una línea}. Entorno: {entorno}.
               Caso: {identificadores no sensibles}. Replicá en solo lectura, escribí
               reproduccion.md con la secuencia y dónde se parte.")
```

Vuelve con `reproduccion.md` y su contrato: `REPLICADO: sí | no`, cuántos saltos y dónde se
parte.

**La base se lee, nunca se escribe.** Si para replicar hace falta insertar o modificar
algo, eso lo hace el usuario: el rastreador describe qué haría falta.

**Si no se pudo replicar**, no se frena la ficha: queda `REPLICADO: no` con qué faltó, la
secuencia inferida del código marcada como tal, y el artifact lo dice. Las soluciones
trabajan sobre eso sabiendo que es una inferencia.

## 3 — Chequear que el síntoma sea el problema

Antes de pedir soluciones, con `reproduccion.md` en la mano, revisá tres cosas y anotalas
en `problema.md`:

- **¿El "debería" está respaldado?** Si el comportamiento esperado no sale de un doc, un
  contrato ni una decisión registrada, es una decisión del usuario, no un bug: preguntale.
- **¿Es un bug de código, de dato o de parametría?** Un dato mal cargado no se arregla con
  un deploy. Si es dato, la ficha puede ser de soporte y no de desarrollo.
- **¿Hay más casos como este?** Si el rastreador vio que la condición afecta a más filas o
  más sociedades, el tamaño del problema cambia, y con él qué solución es proporcional.

## 4 — Seguir en fichar

Con `reproduccion.md` escrita, volvé al paso 4 de `clarabella:fichar`: tres soluciones en
paralelo, crítica con rúbrica, elección del usuario, artifact y ficha.

Para el artifact, la tabla **La secuencia** de `reproduccion.md` es el diagrama: una fila
por salto, actores con nombre propio, el salto que se parte marcado.

## Errores comunes

- **Replicar sobre producción escribiendo** → solo lectura, siempre.
- **Copiar el importe o el CBU del caso** → la referencia a dónde vive, nunca el dato.
- **Dar por bug lo que es una decisión** → si el "debería" no tiene fuente, se pregunta.
- **Pedir el contexto de a poco** → una sola ronda; cinco idas y vueltas cansan al usuario.
- **Pasar a las soluciones sin saber a cuántos afecta** → sin tamaño no hay proporción.
