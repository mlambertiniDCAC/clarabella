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
confirmaciones de lo que el usuario ya pidió.

**Corré `arc land` siempre en background, con la salida a un archivo** — nunca en
foreground esperando a que termine, ni con un timeout largo que lo bloquee. Un land tarda
minutos y en foreground quedás a ciegas: no ves en qué prompt está, no ves si ya pusheó, y
el usuario espera sin novedades. **Prohibido `timeout 240 ... arc land` y cualquier variante
bloqueante.**

```
printf 'y\n' | script -q /dev/null arc land --onto master -- > <scratchpad>/land-D#####.log 2>&1
```

Lanzalo con `run_in_background` del Bash tool (o `&`) y después leé el log para ver dónde
está. El log va al scratchpad de la sesión, no a `/tmp`.

- La salida va al archivo **sin pipe** (`> log 2>&1`): un `| tail` te deja el archivo vacío
  hasta que el comando termine.
- Pasá un `y` por cada confirmación **que pregunta `arc`**, no por cada chequeo del paso 2:
  los hallazgos del paso 2 (autor distinto, por ejemplo) los resolvés vos con el usuario y
  no generan ningún prompt. El prompt seguro es "Land these changes?"; `arc` puede preguntar
  algo más **después** del push, durante la limpieza local.
- `--onto master` explícito: no dependas del default.
- Si aparece un prompt que **no** estaba en el paso 2, cortá el comando y preguntá — ese es
  un hecho nuevo que el usuario no vio.
- Si `arc` queda esperando porque se te acabaron los `y`, leé el log para ver en qué prompt
  quedó y seguí desde el paso 4.b.

## 4.b Si el land se interrumpió

Si `arc land` murió, lo mataste, colgó o salió con error, **no concluyas nada todavía**:
verificá primero (paso 5) y después actuá según lo que encontrás.

| Qué encontraste | Qué significa | Qué hacer |
|---|---|---|
| El commit no está en `origin/master` | No landeó | Relanzá el paso 4 |
| Está en `origin/master` y la revisión `Closed`, pero el repo quedó en `arcpatch-D#####` | **El land salió**; lo que quedó a medias es la limpieza local | Terminala a mano: `git switch master && git pull && git branch -D arcpatch-D#####` |
| Está en `origin/master` pero la revisión sigue abierta | El push salió y el cierre no | Avisale al usuario. **No relances**: volverías a pushear lo mismo |

## 5. Verificar de verdad

**Ni el éxito ni el fracaso salen del log.** Un timeout, un exit ≠ 0 o un error en la
salida **no significan que no landeó**: `arc` pushea a `origin/master` *antes* de terminar
su limpieza local, así que un kill tardío deja el land hecho. Antes de decirle al usuario
cualquier resultado — y con más razón "falló" o "no se pusheó" — chequeá las dos puntas. Es
un `git fetch`: no hay excusa para reportar sin él.

Chequeá las dos puntas:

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
- **Dar por NO landeado lo que dice el log** → el mismo error al revés, y el más caro:
  manda a repetir algo irreversible. Timeout o error no son "no landeó"; ver el paso 4.b.
- **Correr `arc land` en foreground** → bloqueás al usuario minutos a ciegas; va en
  background con log (paso 4).
- **Leer la salida del pty como falla** → el `^D`, el eco de los `y`, el prompt "Land these
  changes?" impreso dos veces y `tput: No value for $TERM and no -T specified` son normales
  con stdin pipeado y sin `$TERM`; no significan que `arc` no leyó la confirmación.
