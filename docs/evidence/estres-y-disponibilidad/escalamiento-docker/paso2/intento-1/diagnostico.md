# Paso 2, intento 1: diagnóstico (2026-12-09)

El primer intento del paso 2 se descartó para la comparación entre 1 y 2 réplicas. Este archivo explica por qué y
conserva los datos como registro; no se borró nada.

## Qué se corrió

- Corrida del 2026-12-09, de 14:39 a 15:08 (hora de Lima), con `performance/run_scaling_steps.py`.
- Spawn rate de 2 usuarios/s y 180 s de carga estable por escalón.
- Primero 1 réplica (25, 50, 100 y 200 usuarios) y después 2 réplicas (25, 50 y 100 usuarios).
- El repositorio, el entorno virtual con Python y Locust, y todas las salidas estaban en el disco E:.

| Réplicas | Usuarios | Peticiones | req/s | p95 (ms) | Errores | Cumple |
|---|---|---|---|---|---|---|
| 1 | 25 | 2 902 | 16,1 | 114 | 0,00 % | Sí |
| 1 | 50 | 5 709 | 31,7 | 221 | 0,00 % | Sí |
| 1 | 100 | 9 125 | 50,7 | 2 191 | 0,01 % | Sí |
| 1 | 200 | 7 605 | 42,2 | 6 650 | 0,00 % | No (punto de quiebre) |
| 2 | 25 | 2 682 | 14,9 | 740 | 0,00 % | Sí |
| 2 | 50 | 4 315 | 24,0 | 2 115 | 0,00 % | Sí |
| 2 | 100 | — | — | — | — | Interrumpido |

Con 2 réplicas el p95 salió peor que con 1, y el disco E: se desconectó durante el escalón de 2 réplicas y 100 usuarios.

## 1. Error del disco E: (NTFS)

E: es un disco duro externo USB (caja JMicron, 1 TB). El registro del sistema de Windows muestra:

| Hora | Origen | Evento |
|---|---|---|
| 15:08:35 | Ntfs (50) | «Error en la escritura demorada»: Windows no pudo guardar todos los datos de `E:\$Mft`; se perdieron datos. |
| 15:09:00 | disk (153) | Se reintentó una operación de E/S en el disco 1. |
| 15:09:44 | Ntfs (98) | El volumen E: se volvió a montar y está correcto. |

Consecuencias:

- El registro de peticiones de `r2-u100` se corta a las 15:08:28: tiene 159 s de ventana estable de los 180 s previstos.
  Sus métricas no se calcularon, y el escalón no cuenta.
- Mientras subía la latencia de ese escalón, el p95 por tramos de 20 s fue 1,8 s, 2,2 s, 1,8 s, 4,0 s, 3,3 s,
  3,6 s, 5,1 s y 6,2 s.
- El script se detuvo con `PermissionError` al escribir en E: y luego con `NotADirectoryError`.
- Después de que E: se volvió a montar, Docker Desktop ya no podía montar archivos de E: (`mkdir /run/desktop/mnt/host/e:
  file exists`). Los archivos están bien; el problema es del montaje de Docker.

Revisión de integridad después del error:

- Los archivos nuevos del repositorio están completos, sin bytes nulos, y el código compila.
- Las 366 pruebas (las unitarias nuevas y la de nombres en inglés) pasan.
- `docker compose config` es válido.
- `git fsck --full` sale con código 0 en los dos repositorios; solo informa objetos sueltos (*dangling*), que son
  normales.
- Los archivos de este intento se leen bien, salvo lo de UTF-8 de la sección 5.

## 2. Huecos del muestreo: la máquina se trababa

El muestreo de recursos debía tomar una muestra cada 2 s.

| Escalón | Intervalo mediano | Huecos de más de 5 s |
|---|---|---|
| r1-u025 | 2,0 s | Ninguno |
| r1-u050 | 2,0 s | Ninguno |
| r1-u100 | 2,1 s | Ninguno |
| r2-u025 | 2,1 s | 14:59:41 (5,9 s), 14:59:47 (6,7 s), 14:59:53 (8,6 s) |
| r2-u050 | **3,2 s** | 6 huecos de 5,5 a 8,4 s, entre 15:01:27 y 15:03:45 |
| r2-u100 | 3,3 s | 15:07:55 (5,1 s) |

En `r2-u025` la mediana de respuesta fue igual a la de 1 réplica: 12 ms en cursos y 17 ms en búsqueda, frente a 12 ms
y 16 ms. El p95 subió solo en tramos puntuales. El tramo de 14:59:42 a 15:00:02 tuvo un p95 de 3,4 s, y en ese mismo
minuto pasaron tres cosas:

- el muestreo tuvo los tres huecos de la tabla;
- la memoria disponible del host bajó a **330 MB**, cuando su media en el escalón fue de 1 102 MB;
- Windows registró un tiempo de espera de DCOM a las 14:59:41.

Es una traba de toda la máquina, no un comportamiento de las réplicas.

## 3. CPU en la ventana estable (`docker stats`)

| Contenedor | 1 réplica, 50 usuarios (media / p95) | 2 réplicas, 50 usuarios (media / p95) |
|---|---|---|
| api-1 | 76 % / 123 % | 93 % / 157 % |
| api-2 | — | 91 % / 158 % |
| PostgreSQL | 19 % / 36 % | 50 % / 106 % |
| nginx | 1,5 % / 2,2 % | 2,9 % / 6,8 % |
| Suma de contenedores (de 400 % = 4 vCPU) | 96 % | 237 % |
| Peticiones con éxito | 5 709 | 4 315 |

- Con 2 réplicas se usó 2,5 veces más CPU para atender un 25 % menos de peticiones.
- PostgreSQL pasó de 19 % a 50 % sin recibir más trabajo por petición. Solo se explica si todo el sistema iba más lento.
- Los 4 vCPU de la VM de Docker son los 4 hilos del i3-1005G1, que tiene 2 núcleos físicos. Esos mismos hilos los usan
  Windows, Locust, VS Code y la E/S del disco USB.
- **La CPU de Locust no se midió.** Es un hueco de este intento. Como dato indirecto, ninguna salida de Locust tiene el
  aviso «CPU usage above 90%», que con el nivel WARNING habría aparecido.

## 4. Otros datos revisados

- **Mismo camino.** Las dos configuraciones pasaron por nginx en `http://localhost:8080`. Con 1 réplica, todas las
  peticiones fueron a `172.30.0.3`: 3 149 en r1-u025 y 6 386 en r1-u050.
- **Reparto con 2 réplicas.** 1 497 y 1 419 (51 % y 49 %) en r2-u025; 2 488 y 2 488 en r2-u050.
- **Errores y reintentos en nginx.**
  - En r2-u025 y r2-u050 el registro de Locust tiene 0 errores y ningún 502. El registro propio de nginx de esos
    escalones se perdió, porque `down -v` recrea los contenedores.
  - En r2-u100 hubo 4 «Connection reset by peer» en 8 388 peticiones: 3 GET se reintentaron con éxito en la otra
    réplica y 1 POST devolvió 502.
  - Causa probable: nginx guarda las conexiones *keepalive* hacia las réplicas hasta 60 s, y Uvicorn las cierra a los
    5 s. Por eso a veces nginx reutiliza una conexión que Uvicorn ya cerró.
- **Conexiones a PostgreSQL.**
  - La aplicación usa el pool por defecto de SQLAlchemy: 5 conexiones fijas y 10 extra, un máximo de 15 por réplica
    y 30 con 2 réplicas.
  - El contenedor tiene `max_connections = 100`.
  - Con la pila sin carga había 5 conexiones inactivas por réplica.
  - El pico durante la carga no se registró; aun en el peor caso queda lejos del límite, y no hubo errores de conexión.
- **Memoria.** La VM de Docker nunca bajó de 2 598 MB disponibles y no usó swap. El mínimo del host fue 330 MB, el
  pico puntual de r2-u025.

## 5. Problema de UTF-8 de Locust

- En todos los escalones, el escritor CSV de Locust falló con `UnicodeEncodeError`. Locust abre sus CSV con la
  codificación de la consola de Windows (cp1252), que no admite la flecha «→» de «[pedido completo] creado→final».
- Por eso `locust_stats_history.csv` está incompleto, `locust_stats.csv` no tiene la fila del pedido completo y los CSV
  de Locust están en cp1252 en vez de UTF-8.
- Las métricas de la tabla no se ven afectadas: salen de `requests.csv.gz`, que escribe `request_recorder.py` en UTF-8.

## Conclusión y cambios para el intento 2

No hay una causa en la aplicación, la base de datos ni nginx que explique que 2 réplicas rindan peor. Las pruebas apuntan
a la máquina anfitriona: el disco USB que falló, las trabas del host y la competencia por CPU en un i3 de 2 núcleos.
Este intento no sirve para comparar 1 y 2 réplicas, y las dos configuraciones se repiten en una misma sesión con estos
cambios:

1. Nada corre desde E: durante la carga. Una copia del backend, un entorno virtual temporal y las salidas quedan en C:.
   Al final las salidas se copian a la carpeta de evidencia y se verifican con SHA-256.
2. El muestreo agrega la CPU del host, la CPU y la memoria del proceso de Locust, y las conexiones de PostgreSQL por
   réplica.
3. Locust corre con `PYTHONUTF8=1`.
4. Las configuraciones se alternan por escalón: 1 réplica y luego 2 con 25 usuarios, y así con cada carga. Cada una
   tiene su propio punto de quiebre.
5. nginx usa `keepalive_timeout 4s` en el `upstream`, menos que los 5 s de Uvicorn, y vale igual para las dos
   configuraciones.
