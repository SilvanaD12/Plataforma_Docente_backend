# Evidencia de Dominio Propio con HTTPS — QA-12

- **Tarea:** QA-12 (`specs/005-atributos-calidad/tasks.md`)
- **Tipo:** Infraestructura / Portabilidad y Seguridad (ISO/IEC 25010)
- **Dominio registrado:** `plataformadocente.dev`
- **Fecha y hora de comprobación:** 18 de noviembre de 2026, 23:15:20 GMT-05:00 (19 de noviembre de 2026, 04:15:20 UTC)
- **Responsables:** Juan (Backend, Render), Silvana (Frontend, Vercel) y Sergio (dominio en Name.com)

---

## 1. Configuración de Infraestructura

1. **Registro del Dominio:**
   - Adquirido en Name.com a través del GitHub Student Developer Pack por Sergio a nombre de un integrante del equipo.
   - Duración: 1 año, con renovación automática desactivada y privacidad de WHOIS activada (verificado en Name.com, ver `name-com-renovacion.png`).

2. **Asignación de Entornos:**
   - **Frontend (Vercel):** `https://plataformadocente.dev` (producción), `https://www.plataformadocente.dev` (redirección 308) y `https://plataforma-docente-frontend.vercel.app` (redirección 308 hacia el dominio principal).
   - **Backend API (Render):** `https://api.plataformadocente.dev` (servicio `plataforma-docente-api.onrender.com`).

---

## 2. Comprobaciones Reales en Producción

### 2.1. Resolución DNS

#### `Resolve-DnsName plataformadocente.dev`
```text
Name                                           Type   TTL   Section    IPAddress                                
----                                           ----   ---   -------    ---------                                
plataformadocente.dev                          A      300   Answer     216.198.79.1                             
```

#### `Resolve-DnsName www.plataformadocente.dev`
```text
Name                           Type   TTL   Section    NameHost                                                        
----                           ----   ---   -------    --------                                                        
www.plataformadocente.dev      CNAME  300   Answer     57ee545a411b118f.vercel-dns-017.com                             

Name       : 57ee545a411b118f.vercel-dns-017.com
QueryType  : A
TTL        : 300
Section    : Answer
IP4Address : 216.198.79.65

Name       : 57ee545a411b118f.vercel-dns-017.com
QueryType  : A
TTL        : 300
Section    : Answer
IP4Address : 64.29.17.65
```

#### `Resolve-DnsName api.plataformadocente.dev`
```text
Name                           Type   TTL   Section    NameHost                                                        
----                           ----   ---   -------    --------                                                        
api.plataformadocente.dev      CNAME  282   Answer     plataforma-docente-api.onrender.com                             
plataforma-docente-api.onrende CNAME  282   Answer     gcp-us-west1-1.origin.onrender.com                              
r.com                                                                                                                  
gcp-us-west1-1.origin.onrender CNAME  282   Answer     gcp-us-west1-1.origin.onrender.com.cdn.cloudflare.net           
.com                                                                                                                   

Name       : gcp-us-west1-1.origin.onrender.com.cdn.cloudflare.net
QueryType  : A
TTL        : 287
Section    : Answer
IP4Address : 216.24.57.18

Name       : gcp-us-west1-1.origin.onrender.com.cdn.cloudflare.net
QueryType  : A
TTL        : 287
Section    : Answer
IP4Address : 216.24.57.16
```

---

### 2.2. Comprobaciones de Redirección y Certificados HTTPS

#### `curl.exe -sS -I https://plataforma-docente-frontend.vercel.app`
```http
HTTP/1.1 308 Permanent Redirect
Cache-Control: public, max-age=0, must-revalidate
Content-Type: text/plain
Date: Thu, 19 Nov 2026 04:15:20 GMT
Location: https://plataformadocente.dev/
Refresh: 0;url=https://plataformadocente.dev/
Server: Vercel
Strict-Transport-Security: max-age=63072000; includeSubDomains; preload
X-Vercel-Id: gru1::dmjd7-1795061720229-df4dad85811d
```

#### `curl.exe -sS -I http://api.plataformadocente.dev/health`
```http
HTTP/1.1 301 Moved Permanently
Date: Thu, 19 Nov 2026 03:22:54 GMT
Content-Type: text/html; charset=utf-8
Connection: keep-alive
Location: https://api.plataformadocente.dev/health
cf-cache-status: DYNAMIC
Server: cloudflare
CF-RAY: a5cc17d9bbdfe7a0-SCL
alt-svc: h3=":443"; ma=86400
```

#### `curl.exe -sS -i https://api.plataformadocente.dev/health`
```http
HTTP/1.1 200 OK
Date: Thu, 19 Nov 2026 03:23:28 GMT
Content-Type: application/json
Transfer-Encoding: chunked
Connection: keep-alive
cf-cache-status: DYNAMIC
content-security-policy: frame-ancestors 'none'
referrer-policy: strict-origin-when-cross-origin
rndr-id: 7b3a0767-e383-4382
Server: cloudflare
vary: Origin
vary: Accept-Encoding
x-content-type-options: nosniff
x-render-origin-server: uvicorn
CF-RAY: a5cc18034ed3c712-SCL
alt-svc: h3=":443"; ma=86400

{"status":"ok"}
```

#### `curl.exe -sS -I https://plataformadocente.dev`
```http
HTTP/1.1 200 OK
Accept-Ranges: bytes
Access-Control-Allow-Origin: *
Age: 15
Cache-Control: public, max-age=0, must-revalidate
Content-Disposition: inline
Content-Length: 916
Content-Type: text/html; charset=utf-8
Date: Thu, 19 Nov 2026 03:22:42 GMT
Etag: "0eb376f4a6270cd5997dfcecc4a4da10"
Last-Modified: Thu, 19 Nov 2026 03:22:26 GMT
Server: Vercel
Strict-Transport-Security: max-age=63072000
X-Vercel-Cache: HIT
X-Vercel-Id: gru1::v64rr-1795058562160-7546fc367a09
```

#### `curl.exe -sS -I http://plataformadocente.dev`
```http
HTTP/1.0 308 Permanent Redirect
Content-Type: text/plain
Location: https://plataformadocente.dev/
Refresh: 0;url=https://plataformadocente.dev/
server: Vercel
```

---

### 2.3. Comprobación Preflight CORS en la API

#### `curl.exe -sS -i -X OPTIONS https://api.plataformadocente.dev/api/v1/courses -H "Origin: https://plataformadocente.dev" -H "Access-Control-Request-Method: GET"`
```http
HTTP/1.1 200 OK
Date: Thu, 19 Nov 2026 03:23:38 GMT
Content-Type: text/plain; charset=utf-8
Transfer-Encoding: chunked
Connection: keep-alive
access-control-allow-methods: DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT, QUERY
access-control-allow-origin: https://plataformadocente.dev
access-control-max-age: 600
content-security-policy: frame-ancestors 'none'
referrer-policy: strict-origin-when-cross-origin
rndr-id: 518c9d3b-065f-458c
Server: cloudflare
vary: Origin, Access-Control-Request-Method, Access-Control-Request-Headers, Access-Control-Request-Private-Network
vary: Accept-Encoding
x-content-type-options: nosniff
x-render-origin-server: uvicorn
cf-cache-status: DYNAMIC
CF-RAY: a5cc18ea19a006d5-SCL
alt-svc: h3=":443"; ma=86400

OK
```

---

### 2.4. Inspección del Bundle JavaScript del Frontend

Descarga del HTML de `https://plataformadocente.dev` e inspección del script `/assets/index-BoaTFLHp.js`:

- **Archivo JS:** `/assets/index-BoaTFLHp.js`
- **Tamaño:** 196 923 caracteres (197 011 bytes)
- **Contiene `api.plataformadocente.dev`:** **Sí** (`True`)
- **Contiene `onrender.com`:** **No** (`False`)
- **Fecha y hora de comprobación:** 18 de noviembre de 2026, 22:23:49 GMT-05:00 (19 de noviembre de 2026, 03:23:49 UTC)
- **Estado:** El redespliegue (*redeploy*) en Vercel se completó exitosamente con `VITE_API_URL=https://api.plataformadocente.dev`, eliminando toda referencia a `onrender.com` del empaquetado del frontend.

---

## 3. Matriz de Cumplimiento de Criterios QA-12

| Criterio | Resultado Observado | ¿Cumple? |
| :--- | :--- | :---: |
| **Certificado válido en ambos (frontend y API)** | `plataformadocente.dev` y `api.plataformadocente.dev` responden con certificados TLS válidos (Cloudflare y Vercel) sin advertencias | **Sí** |
| **Endpoint `/health` responde 200 por HTTPS** | `GET https://api.plataformadocente.dev/health` retorna HTTP 200 con `{"status":"ok"}` | **Sí** |
| **Redirección permanente de HTTP a HTTPS** | `http://api.plataformadocente.dev/health` retorna `301 Moved Permanently`; `http://plataformadocente.dev` retorna `308 Permanent Redirect` | **Sí** |
| **Cabecera CORS para `https://plataformadocente.dev`** | Preflight `OPTIONS` desde `https://plataformadocente.dev` devuelve `access-control-allow-origin: https://plataformadocente.dev` | **Sí** |
| **JS del frontend apunta a la API nueva** | El bundle `/assets/index-BoaTFLHp.js` contiene `api.plataformadocente.dev` y no contiene `onrender.com` | **Sí** |
| **Dirección `.vercel.app` redirigida a `plataformadocente.dev` y fuera de los repositorios** | `curl` a `https://plataforma-docente-frontend.vercel.app` devuelve `308 Permanent Redirect` con `Location: https://plataformadocente.dev/`; no aparece en código ni documentación vigente de los repositorios | **Sí** |
| **0 advertencias de contenido mixto y 0 errores de CORS en la consola** | Comprobado el 04/12/2026 en producción (`https://plataformadocente.dev`, pestaña Exportación de una unidad), con DevTools abierto: la consola no muestra ningún mensaje al filtrar «Mixed» ni al filtrar «CORS» (`frontend-consola-f12-mixed.png` y `frontend-consola-f12-cors.png`), y el panel Issues indica «No issues detected» (`frontend-issues-f12.png`). | **Sí** |

---

## 4. Capturas de Pantalla de Respaldo

Las siguientes capturas de pantalla han sido incorporadas en esta carpeta como respaldo visual:

1. **Registros DNS en Name.com:**
   ![Registros DNS en Name.com](dns-name-com.png)
   *Configuración de DNS en Name.com con el registro `A` de `plataformadocente.dev` hacia `216.198.79.1`, registro `CNAME` de `www.plataformadocente.dev` hacia Vercel y `CNAME` de `api.plataformadocente.dev` hacia `plataforma-docente-api.onrender.com`.*

2. **Name.com: renovación automática desactivada y privacidad de WHOIS activada:**
   ![Name.com: renovación automática desactivada y privacidad de WHOIS activada](name-com-renovacion.png)
   *Panel de administración de `plataformadocente.dev` en Name.com mostrando `Automatic Renewal: OFF`, `Whois Privacy: ON` y `Transfer Locked: ON`.*

3. **Dominio personalizado en Render (Backend):**
   ![Dominio personalizado en Render](render-custom-domain.png)
   *Panel de Render para el servicio `plataforma-docente-api` mostrando `api.plataformadocente.dev` en estado `Verified` y `Certificate Issued`.*

4. **Dominios configurados en Vercel (Frontend):**
   ![Dominios configurados en Vercel](vercel-domains.png)
   *Panel de Domains en Vercel con `plataformadocente.dev` (Production), `www.plataformadocente.dev` (redirección 308) y `plataforma-docente-frontend.vercel.app` en estado `Valid Configuration`.*

5. **Frontend en ejecución en el navegador:**
   ![Frontend en ejecución](frontend-consola.png)
   *Vista de la aplicación web en producción en `https://plataformadocente.dev/courses`.*

6. **Consola F12 filtrada por «Mixed» (04/12/2026):**
   ![Consola F12 filtrada por Mixed](frontend-consola-f12-mixed.png)
   *Sin mensajes de contenido mixto en la consola de producción.*

7. **Consola F12 filtrada por «CORS» (04/12/2026):**
   ![Consola F12 filtrada por CORS](frontend-consola-f12-cors.png)
   *Sin errores de CORS en la consola de producción.*

8. **Panel Issues de DevTools (04/12/2026):**
   ![Panel Issues sin problemas](frontend-issues-f12.png)
   *«No issues detected»: 0 errores, 0 advertencias y 0 avisos.*


---

## 5. Migración del dominio a `.tech` — 11/12/2026

Se conserva la evidencia histórica de noviembre y del 4 de diciembre para el dominio `.dev`. Las comprobaciones de esta sección corresponden al dominio nuevo, validado el 11/12/2026. Durante la transición los dominios `.dev` siguen activos.

### 5.1. Configuración y secuencia de despliegue

| Componente | Configuración verificada |
| --- | --- |
| DNS (Name.com, Sergio) | `@` A → `216.198.79.1`; `www` CNAME → `57ee545a411b118f.vercel-dns-017.com.`; `api` CNAME → `plataforma-docente-api.onrender.com.` |
| Frontend (Vercel, Silvana) | `plataformadocente.tech` en Production; `www.plataformadocente.tech` redirige con 308 al dominio principal |
| Certificado frontend | Tras un fallo inicial de negociación TLS, se solicitó la emisión con `vercel certs issue plataformadocente.tech www.plataformadocente.tech`. Vercel confirmó la creación de la entrada y las comprobaciones HTTPS posteriores respondieron correctamente |
| Backend (Render, Juan) | `https://api.plataformadocente.tech`; CORS permite los orígenes `.tech` con y sin `www`, y mantiene los dos orígenes `.dev` |
| Redespliegue (Vercel, Silvana) | `VITE_API_URL=https://api.plataformadocente.tech` en Production; estado Ready, compilación de 18 s en la captura, desde la rama `main` (merge del PR #46 del frontend) |
| Base de datos (Neon, Sergio) | Proyecto `plataforma-docente-db`, PostgreSQL 18, rama activa `production` usada por Render, AWS US East 2 (Ohio), plan Free; una base y un cómputo con autoscaling de 0,25 a 2 CU. [Ficha de infraestructura de Neon (11/12)](neon-database-20261211.md) |

### 5.2. Comandos y salida de las comprobaciones públicas

Desde la raíz del backend, en un entorno Linux con Python 3 y curl:

```bash
python3 docs/evidence/despliegue-y-mantenibilidad/QA-12/verify-tech.py --out docs/evidence/despliegue-y-mantenibilidad/QA-12/comprobaciones-tech-20261211.txt
```

El [script](verify-tech.py) consulta el DNS público (Google Public DNS), las redirecciones, el estado de salud, los preflight CORS y el JavaScript publicado. Usa peticiones públicas, sin credenciales ni carga concurrente de usuarios. La [salida de ejecución](comprobaciones-tech-20261211.txt) se obtuvo el 11/12/2026 a las 15:43 hora de Lima (20:43 UTC), desde una conexión externa con proxy de salida; contiene los comandos y los campos relevantes de las respuestas. Las capturas del navegador corresponden a comprobaciones manuales hechas por Silvana el mismo día.

| Comprobación | Resultado observado | Estado |
| --- | --- | --- |
| DNS | A y ambos CNAME coinciden con la configuración de Name.com | Cumple |
| Certificado TLS válido en frontend y API | Ambos endpoints HTTPS respondieron 200 mediante curl sin `-k`, con verificación TLS habilitada en el entorno de prueba. El frontend carga sin advertencias visibles en el navegador. | Cumple en el entorno comprobado |
| Acceso por HTTPS | Frontend `/login`: 200; API `/health`: 200 con `{"status":"ok"}`. El navegador carga el formulario y el curso sin advertencias visibles | Cumple |
| Redirección HTTP → HTTPS | Frontend: 308; API: 301 | Cumple |
| Redirección de `www.plataformadocente.tech` | 308 hacia `https://plataformadocente.tech/` | Cumple |
| Preflight CORS (`OPTIONS /api/v1/courses`, método GET, header authorization) | 200 para los cuatro orígenes `.tech` y `.dev`; cada respuesta contiene su `Access-Control-Allow-Origin` correspondiente | Cumple |
| Bundle del frontend | `/assets/index-D88jjFSR.js` contiene `https://api.plataformadocente.tech`; ausencia de `https://api.plataformadocente.dev` y `onrender.com` en ese bundle | Cumple |
| Inicio de sesión y listado de cursos | En Chrome, el docente inició sesión y accedió a Mis cursos. La solicitud autenticada `GET https://api.plataformadocente.tech/api/v1/courses` mostró 200 OK y `Access-Control-Allow-Origin: https://plataformadocente.tech` | Cumple |
| Consola del navegador | En la vista autenticada Mis cursos, la consola no mostró mensajes de CORS ni contenido mixto y DevTools indicó «No issues» | Cumple en la vista comprobada |
| Alias de Vercel `plataforma-docente-frontend.vercel.app` | Continúa redirigiendo con 308 hacia `https://plataformadocente.dev/` | Pendiente decidir el destino definitivo con el equipo |

En la comprobación del 11/12, el nuevo dominio funcionaba para el recorrido comprobado. En esa fecha, la decisión de retirar los dominios `.dev` y cambiar el destino del alias de Vercel seguía pendiente. La actualización del 12/12 se registra en la sección 6. No se ejecutaron pruebas de carga en producción.

### 5.3. Capturas de respaldo (11/12/2026)

Las capturas originales corresponden a la configuración y comprobaciones del equipo. Algunas se recortaron para ocultar información de cuenta y datos de sesión; las URLs, estados y resultados visibles se conservaron.

| Evidencia | Captura |
| --- | --- |
| Registro A del dominio principal | [Consulta DNS pública](comprobaciones-tech-20261211.txt) |
| Registros CNAME de `www` y `api` | [DNS CNAME](tech/dns-tech-cname.webp) |
| Dominios verificados en Vercel | [Dominios](tech/vercel-dominios-tech.webp) |
| Solicitud de emisión TLS completada | [CLI de Vercel](tech/vercel-emision-certificado-tech.webp) |
| URL base de la API en Production | [Variable VITE_API_URL](tech/vercel-variable-api-tech.webp) |
| Redeploy completado | [Estado Ready](tech/vercel-redeploy-tech.webp) |
| Pantalla de inicio de sesión | [Login](tech/frontend-login-tech.webp) |
| Listado de cursos tras iniciar sesión | [Mis cursos](tech/frontend-courses-tech.webp) |
| Petición autenticada y cabecera CORS | [Network](tech/frontend-network-tech.webp) |
| Consola e indicador de problemas | [Console](tech/frontend-console-tech.webp) |

---

## 6. Actualización del alias de Vercel — 12/12/2026

Silvana configuró el alias `plataforma-docente-frontend.vercel.app` para redirigir permanentemente (HTTP 308) a `https://plataformadocente.tech/`. La verificación inicial se realizó a las 08:25:53 de Lima (13:25:53 UTC); las comprobaciones siguientes confirmaron los siguientes resultados:

| Comprobación | Resultado |
| --- | --- |
| Alias de Vercel (sin seguir redirecciones) | HTTP 308; `Location: https://plataformadocente.tech/` |
| Alias de Vercel (siguiendo la redirección) | HTTP 200; URL efectiva `https://plataformadocente.tech/` |
| API de producción `/health` | HTTP 200; `{"status":"ok"}` |

[Evidencia: comandos y resultados observados](alias-vercel-20261212.txt).

La configuración del alias hacia `.tech` queda validada. El eventual retiro de los dominios `.dev`, incluidos los registros DNS y los orígenes CORS correspondientes, debe coordinarse con el equipo. No se recalcula retroactivamente la matriz histórica de 7/7 ni se atribuye una nueva auditoría completa de producción a estas comprobaciones.
