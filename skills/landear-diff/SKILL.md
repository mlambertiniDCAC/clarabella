---
name: landear-diff
description: Usar cuando el usuario quiere LANDEAR una Differential ya aprobada a master con Arcanist — el diff pasó el review y hay que bajarlo al repo. Triggers — "landeá D#####", "arc land de D#####", "bajá ese diff a master", "ya está aprobado, metelo". NO usar para crear la Differential (eso es enviar-review, `arc diff --create`) ni para revisarla (phab-review).
---

# Landear una Differential (arc land)

La contracara de `enviar-review`: aquella crea la Differential, esta la baja a `master`
cuando el review la aprobó. **Es la única skill del flujo que escribe en `master` del remoto
real.**

## Gate — aprobación explícita del usuario en el chat

Necesitás que el usuario haya pedido el land en el chat ("landeá D#####", "dale, bajalo").
No lo infieras de que la revisión esté `Accepted`: que el review haya aprobado el código no
es lo mismo que el usuario haber decidido que entra ahora.

**Ese pedido alcanza para todo el land, confirmaciones de `arc` incluidas.** Lo que sí se
le vuelve a preguntar es lo que cambia *qué* se landea — ver el paso 2.

## 0. Encontrar `arc`

`arc` **no está en el PATH de las shells no interactivas**: el export vive en `~/.zshrc`,
que zsh solo lee en shells interactivas. Desde la herramienta Bash hay que exportarlo en
cada comando:

```
export PATH="$PATH:$HOME/Documents/deCampoaCampo/arcanist/bin"
```

Corriendo no interactivo, **todo comando de `arc` necesita `--` al final** (incluso los que
no llevan argumentos), o tira `Missing required "--" in argument list`.

## 1. Leer la revisión y ubicar el repo

Conduit anda sin TTY y sin working copy:

```
echo '{"constraints":{"ids":[19669]}}' | arc call-conduit --conduit-uri=https://soporte.decampoacampo.com/ differential.revision.search --
```

De ahí salen `status`, `authorPHID` y `repositoryPHID`. El repo se resuelve con
`diffusion.repository.search` sobre ese PHID, que devuelve el nombre y la URI
(`ssh://git@soporte.decampoacampo.com:8022/diffusion/<id>/<nombre>.git`).

**Los repos del workspace se clonan en `microservicios/`**, aunque sean frontends o MFEs.
Si el repo de la revisión no está clonado, cloná ahí — nunca en el scratchpad ni en un temp.

## 2. Chequear antes de tocar nada, y contarle al usuario lo que encontrás

`arc land` pregunta por cada una de estas cosas cuando aparecen. Averiguálas vos **antes**
y decíselas al usuario en el mismo mensaje en que arrancás, para que no se entere por un
prompt a medio camino:

| Qué chequear | Cómo | Si da positivo |
|---|---|---|
| Estado ≠ `Accepted` | `status.value` del paso 1 | **FRENÁ** y preguntá: landear algo no aprobado es decisión suya |
| Revisiones padre abiertas | `edge.search` con `types:["revision.parent"]` | **FRENÁ**: hay que landear el padre primero |
| La revisión es de otro autor | `authorPHID` ≠ `user.whoami` | **Avisá por nombre** ("D##### es de @fulano") y seguí: es normal que el TL landee el diff de otro |
| Builds fallados o corriendo | Harbormaster / la web de la revisión | **FRENÁ** y mostrale qué build está en rojo |

Resolvé los PHIDs de usuario a nombre con `user.query` antes de nombrarlos.

## 3. Preparar el repo y aplicar el patch

```
git -C microservicios/<repo> switch master && git -C microservicios/<repo> pull
arc patch D##### --
```

`arc patch` crea y checkea la branch `arcpatch-D#####` **conservando la autoría original**
del commit (vos quedás como committer). Verificalo antes de seguir:

```
git log -1 --format='Author: %an <%ae>%nCommitter: %cn <%ce>'
git diff --stat master..HEAD
```

Si el patch no aplica limpio → **FRENÁ** y avisá qué archivos chocan. No resuelvas
conflictos vos.

## 4. Landear

**`arc land` exige una TTY.** Arcanist llama a `phutil_console_require_tty()` *antes* de
mirar las respuestas guardadas en config, así que escribir `prompts` en `.git/arc/config`
**no sirve** — tira `PhutilConsoleStdinNotInteractiveException` igual. Tampoco hay flag
tipo `--yes`.

La forma que funciona es darle una TTY de verdad con `script` y pasarle por stdin las
confirmaciones de lo que el usuario ya pidió:

```
printf 'y\ny\n' | script -q /dev/null arc land --onto master --
```

- Pasá un `y` por cada confirmación que esperás: "Land these changes?" siempre, más una por
  cada fila del paso 2 que haya dado positivo y el usuario ya haya visto.
- Si se te acaban los `y`, `arc` queda esperando y el comando cuelga. Mandalo a background
  o con timeout corto, escribí la salida a un archivo **sin pipe** (`> log 2>&1`, porque un
  `| tail` te deja el archivo vacío hasta que termine) y leela para ver en qué prompt quedó.
- `--onto master` explícito: no dependas del default.
- Si aparece un prompt que **no** estaba en el paso 2, cortá el comando y preguntá — ese es
  un hecho nuevo que el usuario no vio.

## 5. Verificar de verdad

El log de `arc` no alcanza. Chequeá las dos puntas:

```
git -C microservicios/<repo> fetch origin && git -C microservicios/<repo> log --oneline -3 origin/master
echo '{"constraints":{"ids":[#####]}}' | arc call-conduit --conduit-uri=https://soporte.decampoacampo.com/ differential.revision.search --
```

Está landeado cuando el commit squasheado aparece en `origin/master` **y** la revisión
figura `Closed`. Reportá el hash corto y, si el CI ya bumpeó la versión, también eso.

## Errores comunes

- **Clonar el repo fuera de `microservicios/`** → el workspace espera los repos ahí.
- **Guardar las respuestas en `.git/arc/config`** → no sirve, arc pide TTY antes de leerlas.
- **Correr `arc land` sin `script`** → excepción de stdin no interactiva, sin landear nada.
- **Devolverle los prompts al usuario** para que los tipee él → es el trabajo de esta skill;
  ver `no-gatear-cada-paso-del-ticket` en memoria.
- **Landear con padres abiertos** → master queda con código que depende de algo que no está.
- **Dar por landeado lo que dice el log** → verificá `origin/master` y el estado `Closed`.
