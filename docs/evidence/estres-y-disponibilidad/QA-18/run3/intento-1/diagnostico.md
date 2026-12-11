# run3, intento 1: diagnóstico (2026-12-09, 19:46 a 20:04 hora local)

Corrida de disponibilidad en la pila local `platform5e-scale`: 1 réplica, 35 usuarios, 16 min de carga estable y 3
`kill -9` al proceso de la API separados unos 4 min, con `monitor_availability.py` sondeando `/health` por el
balanceador (nginx, `http://localhost:8080/health`). `LLM_PROVIDER=rules`, sin claves de IA. Python, Locust y las
salidas corrieron desde C: y se copiaron aquí con verificación SHA-256 (`sha256sums.txt`).

**Este intento no da el MTTR oficial.** El monitor de este intento esperaba la respuesta de cada sondeo antes de
enviar el siguiente: cuando `/health` tardaba más de 1 s, el siguiente sondeo salía tarde. Con la regla aprobada antes
de la corrida (más de 2 s entre envíos de sondeo durante una caída: la caída no vale para el MTTR), solo vale 1 de las
3 caídas. El monitor se cambió para enviar a intervalo fijo sin esperar la respuesta anterior, y run3 se repite.

## Las 3 caídas

Horas locales (-05:00). «Muerte» es el primer fallo que ve el tráfico; Docker la registra más tarde.

| | Caída 1 | Caída 2 | Caída 3 |
|---|---|---|---|
| `kill -9` emitido | 19:50:06.157 | 19:54:05.591 | 19:58:05.582 |
| Primer fallo de la carga | 19:50:13.59 (+7.4 s) | 19:54:06.87 (+1.3 s) | 19:58:06.35 (+0.8 s) |
| Primer sondeo de `/health` sin 200 | 19:50:13.041 | 19:54:07.732 | 19:58:06.737 |
| `die` de Docker | 19:50:16.999 | 19:54:07.651 | 19:58:08.326 |
| `start` de Docker | 19:50:17.952 | 19:54:08.886 | 19:58:09.052 |
| Uvicorn arrancado («Started server process») | 19:50:47.664 (+29.7 s desde `start`) | 19:54:13.214 (+4.3 s) | 19:58:16.175 (+7.1 s) |
| Primer `/health` con 200 por nginx | 19:50:48.732 | 19:54:14.732 | 19:58:16.732 |
| Último fallo de la carga | 19:50:47.967 | 19:54:14.131 | 19:58:16.168 |
| healthy de Docker | 19:51:27.812 | 19:54:14.386 | 19:58:20.522 |
| Caída por `/health` (primer no-200 → primer 200) | **35.69 s** | **7.00 s** | **10.00 s** |
| Caída con el criterio del monitor (200 en menos de 1 s y 30 s limpios) | 159.92 s | 8.00 s | 10.99 s |
| Muerte → healthy según Docker (`FinishedAt` → healthy) | 71.07 s | 7.08 s | 12.30 s |
| Mayor intervalo entre envíos de sondeo | 6.76 s | 1.05 s | 2.07 s |
| ¿Vale para el MTTR? (límite 2 s) | No | Sí | No |
| Host en el minuto de la caída: CPU media / memoria disponible mínima | 98 % / 319 MB | 56 % / 565 MB | 57 % / 1252 MB |

Healthcheck del contenedor: `Interval` 5 s, `Timeout` 3 s, `StartPeriod` 20 s, `Retries` 3 (la sonda de Python usa
2 s de tiempo límite). Docker marcó la API como unhealthy a las 19:50:05.236, 1 s antes de emitir el kill 1, y otra vez
a las 19:50:58.690, después del reinicio.

Los intervalos de más de 2 s salieron de sondeos lentos, no de pausas del monitor: el sondeo que abre cada intervalo
tardó lo mismo en responder (6761 ms el de las 19:51:02.955; 2073 ms el 504 de las 19:58:06.737).

MTTR de este intento, solo como referencia:

| Criterio | MTTR |
|---|---|
| Regla aprobada: solo caídas sin intervalos de más de 2 s entre sondeos | 8.00 s (n = 1) |
| Las 3 caídas, primer no-200 → primer 200 de `/health` | 17.56 s |
| Las 3 caídas, criterio del monitor | 59.64 s |

**Disponibilidad con fallas inyectadas cada 4 min: 83,54 %.** No es la disponibilidad real del sistema: las 3 caídas
las provocó la prueba. (`run3-summary.md` de este intento se generó antes de cambiar la etiqueta y todavía dice
«Disponibilidad observada».) Fallas espontáneas: 0 en 18,12 min, así que el MTBF es mayor que 18,12 min.

Fuentes: `run3-health-raw.csv`, `run3-incidents.csv`, `run3-probe-check.csv` (de
`run_scaling_events.py probe-check`), `run3-injections.csv`, `run3-recovery-docker.csv`, `run3-docker-events.txt`,
`run3-api-startup.log` (`docker logs -t`, solo las líneas de arranque) y `run3-locust/requests.csv.gz`.

## Por qué la caída 1 tardó más: saturación del host entre 19:48 y 19:52

Con 1 muestra de `resources.csv` cada 2 s se esperan unas 20 a 30 por minuto. Entre 19:48 y 19:50 el muestreador solo
tomó 2 a 8, con huecos de 23,5 s y 33,6 s justo antes del kill 1:

| Minuto | CPU media del host | Memoria disponible mínima | Muestras |
|---|---|---|---|
| 19:46 | 59 % | 630 MB | 5 |
| 19:47 | 60 % | 520 MB | 20 |
| 19:48 | 98 % | 319 MB | 6 |
| 19:49 | 89 % | 328 MB | 2 |
| 19:50 | 98 % | 361 MB | 8 |
| 19:51 | 88 % | 413 MB | 10 |
| 19:52 | 78 % | 380 MB | 16 |
| 19:53 | 71 % | 851 MB | 18 |
| 19:54 a 20:02 | 48 a 64 % | 444 a 1252 MB | 17 a 23 |

La memoria del host no bajó de 300 MB, la VM de Docker tuvo unos 2,7 GB disponibles y no usó swap: no se cumplió la
condición de parada.

La saturación retrasó las tres fases de la caída 1:

1. **El kill.** `docker run --rm --pid=host nginx:1.28.0-alpine kill -9` tardó unos 7 s en surtir efecto, frente a
   1 s en las otras dos.
2. **El arranque.** Uvicorn tardó 29,7 s desde el `start` del contenedor hasta «Started server process», frente a
   4 a 7 s en las otras dos. El tiempo se va antes de ese mensaje, al importar la aplicación; el arranque en sí
   («Waiting for application startup» → «Application startup complete») tardó 0,3 s. El contenedor usó entre 135 % y
   330 % de CPU en ese tramo.
3. **Después del reinicio.** `/health` siguió respondiendo con 200 pero lento (2,2 s a las 19:51:00 y 6,8 s a las
   19:51:02). Por eso el criterio del monitor no da el servicio por recuperado hasta las 19:52:52, aunque los
   errores de la carga terminaron a las 19:50:48.

Qué causó la saturación no quedó demostrado. La parte medida de la pila (contenedores y Locust) también subió en ese
tramo, pero cerca de la mitad de la CPU del host estaba fuera de ella, y el muestreador de este intento no registraba
los procesos de Windows. Por eso la caída 1 no se descarta del MTTR por esta causa. Para el intento 2, el
muestreador guarda cada 10 s los 5 procesos del host con más CPU (`host-processes.csv`).

La cola de generación muestra la misma saturación desde dentro de la aplicación
(`run3-generation-requests.txt`, consulta a la base después de la corrida):

| Minuto de creación (local) | Pedidos creados | Espera media en cola (s) | Espera máxima (s) | Interrumpidos |
|---|---|---|---|---|
| 19:47 | 131 | 0,1 | 1,2 | 0 |
| 19:48 | 53 | 17,8 | 52,5 | 0 |
| 19:49 | 23 | 56,6 | 64,3 | 15 |
| 19:50 | 7 | 15,6 | 15,6 | 6 |
| 19:51 | 49 | 7,7 | 13,6 | 0 |
| 19:52 | 92 | 4,0 | 14,0 | 0 |
| 19:53 en adelante | 108 a 151 | 0,1 a 0,7 | 0,3 a 8,6 | 0 |

Antes del kill 1, los pedidos ya esperaban casi 1 min en cola. Con los datos de este intento no se puede saber si la
cola se llenó por la CPU del host o al revés.

## Pedidos de generación interrumpidos

El kill 1 cortó **21 pedidos de generación**, creados entre 19:49:06 y 19:50:11: 2 en proceso y 19 en cola. Al
reiniciar, la API los marcó `interrupted` a las 19:51:18 con el código `REQUEST_INTERRUPTED` y el mensaje «El servidor
se reinició mientras se generaba el pedido. Los recursos ya generados siguen en revisión; crea un pedido nuevo…». No
quedaron colgados, pero el docente tiene que volver a pedirlos. Los kills 2 y 3 no interrumpieron ningún pedido.

En las estadísticas de Locust solo aparecen **5** como fallo («el pedido no terminó en 120 s», registrados entre
19:51:14 y 19:51:23): Locust los dio por vencidos a los 120 s de su POST, antes de ver la marca `interrupted`. Los otros 16 no aparecen como
fallo porque el locustfile cuenta `interrupted` como estado final (`FINAL_STATUSES` en
`backend/performance/locust/payloads.py`). Es una limitación de la medición, no se cambió el locustfile.

## Cambios para el intento 2

- **Monitor de /health.** Envía un sondeo cada 1 s a intervalo fijo, sin esperar la respuesta anterior, cada uno con
  su propio tiempo límite de 10 s (el mismo umbral de lentitud del criterio de falla). Registra la hora de envío
  (`timestamp`) y la de respuesta (`responded_at`). Las pruebas unitarias cubren un `/health` lento que no debe abrir
  huecos entre envíos. En una prueba de 15 s contra la pila en reposo, los envíos salieron cada 0,998 a 1,001 s.
- **Muestreador del host.** Agrega `host-processes.csv` con los 5 procesos de Windows con más CPU cada 10 s, en su
  propio hilo. Cada pasada cuesta unos 0,7 s de CPU (unos 7 % de un núcleo).
- **Resumen.** La disponibilidad con caídas inyectadas se etiqueta «disponibilidad con fallas inyectadas cada N min».
- **Regla de huecos.** Sin cambios: más de 2 s entre envíos de sondeo durante una caída invalida esa caída para el MTTR.
