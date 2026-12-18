"""Completa el Documento de Pruebas de Caja Negra con la corrida E2E.

Uso: python llenar_caja_negra.py <docx_entrada> <carpeta_full_journey> <docx_salida>
Lee capturas/indice.csv y capturas/NN-*.png de la carpeta de evidencia.
"""
import copy, csv, re, sys, glob, os
import docx
from docx.shared import Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from PIL import Image

ent, carpeta, sal = sys.argv[1:4]
cap_dir = os.path.join(carpeta, "capturas")
R = {}
for r in csv.DictReader(open(os.path.join(cap_dir, "indice.csv"), encoding="utf-8-sig")):
    R[r["captura"][:2]] = r
assert len(R) == 31, f"el índice tiene {len(R)} capturas, se esperaban 31"
commit = R["01"]["commit"]
fecha_corrida = R["01"]["fecha"]
cuenta = re.search(r"docente\.\d+@plataformadocente\.test", R["04"]["nota"]).group(0)
bloqueo = (re.search(r"bloqueo\.\d+@plataformadocente\.test", R["06"]["nota"]) or [None])[0] if re.search(r"bloqueo\.\d+@", R["06"]["nota"]) else "un correo aparte"
if not isinstance(bloqueo, str):
    bloqueo = re.search(r"bloqueo\.\d+@plataformadocente\.test", R["06"]["nota"]).group(0)

def citado(nn):
    m = re.findall(r"«([^»]*)»", R[nn]["nota"])
    return re.sub(r"\s+", " ", m[-1]).strip() if m else ""

def codigo(nn):
    return R[nn]["respuesta"].split("→")[-1].strip()

CAP = {
 "01": "Registro con los campos vacíos: el navegador bloquea el envío",
 "02": "Correo sin «@»: validación del navegador",
 "03": f"Correo ya registrado: {codigo('03')}",
 "04": "Cuenta creada (201) y sesión iniciada en «Mis cursos»",
 "05": "Contraseña incorrecta: 401 con mensaje genérico",
 "06": f"Sexto intento fallido: {codigo('06')}",
 "07": "Sin sesión: redirección a /login y 401 de la API",
 "08": "Inicio de sesión correcto (200)",
 "09": "Archivo .jpg rechazado en el navegador",
 "10": "Archivo de 26 MB rechazado en el navegador",
 "11": "Sin autorizar el uso del material: carga bloqueada",
 "12": "PDF subido y procesado, con sus fragmentos",
 "13": "Unidad sin material procesado: aviso en Generación",
 "14": "Evidencia recuperada con página y relevancia",
 "15": "Artículo importado de Wikipedia en español",
 "16": f"Tema no cubierto: {codigo('16')}",
 "17": "Selector de tipos filtrado por modalidad",
 "18": "Vista previa del plan antes de confirmarlo",
 "19": "Plan en borrador con el propósito editado",
 "20": "Plan aprobado: Generar habilitado",
 "21": "Plan sin aprobar: Generar deshabilitado",
 "22": f"Pedido con una versión vieja del plan: {codigo('22')}",
 "23": "Sin pantalla de error: se cubre con CP-PLAN-07",
 "24": "Sin pantalla de error: se cubre con CP-GEN-07",
 "25": "Pedido de generación aceptado (202)",
 "26": "Pedido terminado: recursos enviados a Revisión",
 "27": "Recursos pendientes junto a los fragmentos que citan",
 "28": f"Exportar sin recursos aprobados: {codigo('28')}",
 "29": "Conteos reales por estado tras aprobar y descartar",
 "30": "Descarga de Moodle XML, SCORM y HTML",
 "31": "Historial de descargas del docente",
}

v19 = re.search(r"versión (\d+)", R["19"]["nota"])
v19 = v19.group(1) if v19 else "?"
v20 = re.search(r"versión (\d+)", R["20"]["nota"])
v20 = v20.group(1) if v20 else "?"
estados = re.search(r"Pendientes \(\d+\) · Aprobados \(\d+\) · Descartados \(\d+\)", R["29"]["nota"])
estados = estados.group(0) if estados else R["29"]["nota"]
descargados = R["30"]["nota"].replace("Descargados: ", "")

OBT = {
1: [
 f"1. Difiere de lo esperado. El navegador no deja enviar el formulario porque los campos son obligatorios (atributo required) y muestra «{citado('01')}». No hay llamada a la API, así que el 422 esperado no se observa. La cuenta no se crea.",
 f"2. Difiere en el mismo sentido. El campo de correo es de tipo email y el navegador lo rechaza: «{citado('02')}». No hay llamada a la API ni 422. La cuenta no se crea.",
 f"3. Difiere en el código. La API responde {codigo('03')} y no DUPLICATE_RECORD; la pantalla muestra «{citado('03')}». Se registra en «Errores».",
 f"4. Coincide. POST /api/v1/accounts responde 201, la aplicación inicia la sesión y muestra «Mis cursos». Cuenta creada: {cuenta}.",
],
2: [
 f"1. Coincide. La API responde {codigo('05')} y la pantalla muestra «{citado('05')}», el mismo mensaje que si la cuenta no existiera.",
 f"2. Coincide en parte. Tras cinco intentos fallidos con {bloqueo}, el sexto responde {codigo('06')} y la pantalla muestra «{citado('06')}». La cabecera Retry-After no quedó registrada en esta corrida.",
 "3. Coincide. Sin sesión, la ruta /downloads redirige a /login, y una consulta a la API sin token (GET /api/v1/courses) responde 401.",
 f"4. Coincide. POST /api/v1/sessions responde 200 y se muestra «Mis cursos». El bloqueo se provocó con un correo distinto, así que la cuenta {cuenta} quedó libre y no hizo falta esperar los quince minutos.",
],
3: [
 f"1. Difiere de lo esperado. El navegador rechaza el archivo .jpg antes de enviarlo: «{citado('09')}». No hay llamada a la API ni 400.",
 "2. Difiere de lo esperado. El navegador rechaza el archivo de 26 MB antes de enviarlo: «El archivo excede el tamaño máximo permitido de 25 MB.». El archivo no llega a la API, así que el 413 del middleware no se observa en esta corrida; ese límite lo cubre la prueba QA-16.",
 f"3. Coincide. Con la casilla «Autorizo el procesamiento de este material para la generación de recursos.» desmarcada, la carga no se envía y aparece «{citado('11')}».",
 f"4. Coincide. protocolos_tcp_udp.pdf queda en estado PROCESADO con sus fragmentos indexados («Ver fragmentos»). La franja registra {R['12']['respuesta'].split('/process')[0].split(' ')[0]} …/process → 200.",
],
4: [
 "1. Difiere de lo esperado. No aparece el 400 NO_PROCESSED_MATERIAL: la pestaña Generación muestra «Esta unidad todavía no tiene material procesado.» con un enlace a Material, y no deja planificar. La regla se cumple en la pantalla, antes de llegar a la API.",
 "2. Coincide, con una observación. La búsqueda «diferencias entre TCP y UDP» devuelve los fragmentos con su página y su relevancia normalizada (el primero, 100 %). Todos llegan en modo LÉXICO (BM25): la parte vectorial no participó. Se registra en «Errores».",
 f"3. Coincide en parte. El tema «Protocolo de control de transmisión» se importa de Wikipedia en español ({codigo('15')}) y queda como «Artículo de fuente abierta», procesado. La tarjeta no muestra la licencia CC BY-SA 4.0. Se registra en «Errores».",
],
5: [
 f"1. Coincide. La API responde {codigo('16')} con el mensaje «{citado('16')[:160]}…», que nombra los términos que faltan. No se crea el plan.",
 "2. No alcanzable desde la interfaz: el selector solo ofrece los tipos compatibles con la modalidad elegida. El 422 RESOURCE_TYPE_NOT_IN_MODALITY se documenta con la prueba de backend CP-GEN-06.",
 "3. Coincide. POST /api/v1/generation-plans responde 201 y el plan queda «Borrador · versión 1», armado por el planificador por reglas, con sus conceptos y los fragmentos que lo respaldan.",
 (f"4. Coincide. Al guardar el propósito editado, el plan pasa a la versión {v19}." if v19 == "2"
  else f"4. Difiere. Tras guardar el propósito editado, la versión registrada es {v19} y no 2. El propósito editado se conserva."),
 f"5. Coincide. POST …/approve responde 200, el plan queda aprobado (versión {v20}), la pantalla indica «Plan aprobado. Ya puedes generar.» y se habilita Generar.",
],
6: [
 "1. Difiere en la forma. Con el plan en borrador, el botón Generar está deshabilitado y la interfaz no envía el pedido, así que el 422 PLAN_NOT_APPROVED no se observa. Se cubre con la prueba de backend CP-PLAN-06.",
 f"2. Coincide. Un pedido con la versión anterior del plan, enviado por API con la sesión del docente, responde {codigo('22')}. No se crea ningún pedido.",
 "3. No alcanzado en este recorrido: exige reprocesar el documento después de aprobar el plan. Se cubre con la prueba de backend CP-PLAN-07.",
 "4. No alcanzado desde la interfaz, que admite un pedido por plan. Se cubre con la prueba de backend CP-GEN-07.",
 "5. Coincide. POST /api/v1/generation-requests responde 202, la secuencia avanza un paso por ítem hasta «Terminado» y los recursos pasan a Revisión con su verificación. El plan lo armó el planificador por reglas y la corrida se hizo con LLM_PROVIDER=rules y temperatura 0.",
],
7: [
 "1. Coincide. Cada recurso pendiente se muestra junto a los fragmentos que cita, con su documento y su página.",
 f"2. Coincide. La exportación responde {codigo('28')}: «{citado('28')[:150]}».",
 f"3. Coincide. Se descartó el glosario y se aprobó la pregunta de opción múltiple. Conteos: {estados}.",
],
8: [
 f"1. Coincide. Se descargaron {descargados}. El Moodle XML está bien formado, el ZIP contiene imsmanifest.xml y la SCO, y ninguno de los tres archivos contiene marcadores de cita F1 o F2.",
 "2. Coincide. El historial «Mis descargas» muestra las tres descargas (Moodle, SCORM y documento de la unidad) con su fecha, formato, archivo, curso y unidad.",
],
}

ERRORES = [
 "• Validación en el navegador antes que en la API (escenarios 1 y 3). Los campos vacíos, el correo mal formado, el tipo de archivo y el tamaño se detienen en el navegador, así que los 422, 400 y 413 que esperaba el diseño de la prueba no se observan en la corrida de interfaz. No es una falla de seguridad: la API mantiene sus validaciones (el 413 lo cubre QA-16), pero el resultado obtenido no coincide con el esperado y se declara.",
 f"• Cuenta duplicada. El registro responde {codigo('03')}, no DUPLICATE_RECORD, y su mensaje revela que el correo ya existe; el inicio de sesión mantiene el mensaje genérico. Es una diferencia de criterio entre las dos pantallas, no una falla de la protección de QA-08.",
 "• Recuperación solo léxica. En esta corrida toda la evidencia se recuperó por BM25 y la aplicación lo avisa («La búsqueda en el material usó solo palabras clave»). La extensión vector está activa en la base, pero la parte vectorial no participó; la causa probable es que la corrida usa LLM_PROVIDER=rules, sin proveedor de embeddings. La recuperación híbrida con RRF no queda demostrada por esta corrida.",
 "• Licencia de la fuente abierta. El artículo importado de Wikipedia no muestra su licencia CC BY-SA 4.0 en la tarjeta del material.",
 "• Cabecera Retry-After. La corrida no registra los encabezados de la respuesta 429, así que la cabecera no queda evidenciada.",
 "• Condiciones impedidas por la interfaz. Sin material procesado (escenario 4) y con el plan en borrador (escenario 6), la pantalla impide la acción en vez de mostrar el error de la API. Los códigos se cubren con las pruebas de backend indicadas.",
 "• Marcadores de cita F1/F2 en las exportaciones. Revisados los tres archivos descargados en esta corrida (Moodle XML, SCORM y HTML): ninguno los contiene.",
]

NOTAS = [
 f"• Corrida de referencia: {fecha_corrida}, commit {commit} del frontend, resultado «1 passed» en Playwright (proyecto real-backend). Cuenta de la corrida: {cuenta}.",
 "• La corrida se ejecuta con LLM_PROVIDER=rules y LLM_TEMPERATURE=0, para que dos ejecuciones del mismo commit den el mismo resultado. Cada corrida crea una cuenta nueva con la fecha y hora en el correo.",
 "• El bloqueo por intentos del escenario 2 se provocó con un correo aparte, así que no fue necesario esperar quince minutos.",
 "• Los mensajes de validación del navegador (capturas 01 y 02) aparecen en el idioma del navegador de la prueba.",
 "• Las capturas, su índice con fecha, commit y respuesta HTTP, el video de la ejecución y los archivos exportados quedan en docs/evidence/e2e/full-journey/ del repositorio del frontend. Los pasos no alcanzados están en pasos-no-alcanzados.md de esa carpeta.",
]

d = docx.Document(ent)
P = d.paragraphs

def limpiar_formato(p):
    pPr = p._p.pPr
    if pPr is not None:
        for tag in ("w:pBdr", "w:shd"):
            for e in pPr.findall(qn(tag)):
                pPr.remove(e)
    for r in p.runs:
        r.font.color.rgb = None
        r.font.highlight_color = None
        rPr = r._r.rPr
        if rPr is not None:
            for e in rPr.findall(qn("w:shd")):
                rPr.remove(e)

def poner_texto(p, texto):
    runs = p.runs
    runs[0].text = texto
    for r in runs[1:]:
        r._r.getparent().remove(r._r)

def borrar(p):
    p._p.getparent().remove(p._p)

ANCHO, ALTO = 15.5, 21.0
escenario = 0
quitar = []
for p in list(P):
    t = p.text.strip()
    if t.startswith("Escenario ") and ":" in t and len(t) < 90:
        escenario = int(t.split()[1].rstrip(":"))
    m = re.match(r"\[ Pegar aquí\s+(\d\d)-[\w-]+\.png \]", t)
    if m:
        nn = m.group(1)
        archivo = glob.glob(os.path.join(cap_dir, f"{nn}-*.png"))[0]
        w, h = Image.open(archivo).size
        ancho = min(ANCHO, ALTO * w / h)
        limpiar_formato(p)
        pPr = p._p.pPr
        if pPr is not None:
            for e in pPr.findall(qn("w:spacing")) + pPr.findall(qn("w:ind")):
                pPr.remove(e)
        p.paragraph_format.space_before = Cm(0.2)
        p.paragraph_format.line_spacing = 1.0  # w:lineRule="auto": sin esto la imagen se recorta a una línea
        p.paragraph_format.keep_with_next = True
        poner_texto(p, "")
        p.runs[0].add_picture(archivo, width=Cm(ancho))
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        continue
    if t.startswith("Debe verse:"):
        quitar.append(p)
        continue
    m = re.match(r"Ilustración (\d\d):", t)
    if m:
        nn = m.group(1)
        f = R[nn]["fecha"]
        p.runs[0].text = f"Ilustración {nn}: {CAP[nn]} · {R[nn]['entorno']} · {f} · commit {R[nn]['commit']}"
        if len(p.runs) > 1:
            p.runs[1].text = "  |  Fuente: Plataforma Docente, corrida automatizada con Playwright"
            for r in p.runs[2:]:
                r._r.getparent().remove(r._r)
        continue
    if t.startswith("Completar tras la corrida"):
        lineas = OBT[escenario]
        limpiar_formato(p)
        poner_texto(p, lineas[0])
        ancla = p._p
        for linea in lineas[1:]:
            nuevo = copy.deepcopy(p._p)
            ancla.addnext(nuevo)
            ancla = nuevo
            np_ = docx.text.paragraph.Paragraph(nuevo, p._parent)
            poner_texto(np_, linea)
        continue
    if t.startswith("Los apartados «Resultado obtenido» y las capturas"):
        limpiar_formato(p)
        poner_texto(p, f"Completado con la corrida automatizada del {fecha_corrida} (commit {commit} del frontend), que terminó con «1 passed». Cada resultado obtenido sale de esa corrida y de su índice de capturas; donde difiere de lo esperado se dice, y se registra en «Errores».")
        continue
    if t.startswith("Navegador Chromium sobre Windows"):
        poner_texto(p, "Navegador Chromium controlado por Playwright 1.65.1 sobre Windows, frontend local en Vite 6.4.6 (puerto 5199) y backend local FastAPI (puerto 8000) contra PostgreSQL 17 con la extensión vector en Neon, en una base de prueba aparte. La corrida se automatiza con Playwright en el proyecto real-backend.")
        continue
    if t.startswith("Se llama al módulo de cuentas del backend, ruta POST /api/v1/sessions"):
        poner_texto(p, "Se llama al módulo de cuentas del backend, ruta POST /api/v1/accounts para el alta del docente. Las entradas se validan con esquemas Pydantic que rechazan campos desconocidos.")
        continue
    if t.startswith("• En la retroalimentación de las preguntas exportadas"):
        ancla = p._p
        poner_texto(p, ERRORES[0])
        for linea in ERRORES[1:]:
            nuevo = copy.deepcopy(p._p); ancla.addnext(nuevo); ancla = nuevo
            poner_texto(docx.text.paragraph.Paragraph(nuevo, p._parent), linea)
        continue
    if t.startswith("• El registro de una cuenta con un correo ya existente") or t.startswith("Añadir aquí cualquier otra diferencia"):
        quitar.append(p)
        continue
    if t.startswith("• La corrida se ejecuta con LLM_TEMPERATURE=0"):
        ancla = p._p
        poner_texto(p, NOTAS[0])
        for linea in NOTAS[1:]:
            nuevo = copy.deepcopy(p._p); ancla.addnext(nuevo); ancla = nuevo
            poner_texto(docx.text.paragraph.Paragraph(nuevo, p._parent), linea)
        continue
    if t.startswith("• El bloqueo por intentos del escenario 2 dura") or t.startswith("• Las capturas, su índice con fecha y commit, y el video"):
        quitar.append(p)
        continue

# Parámetro que faltaba en el escenario 1
for p in d.paragraphs:
    if p.text.strip() == "• Campo Contraseña":
        nuevo = copy.deepcopy(p._p); p._p.addnext(nuevo)
        poner_texto(docx.text.paragraph.Paragraph(nuevo, p._parent), "• Campo Repite la contraseña")
        break

for p in quitar:
    borrar(p)
d.save(sal)

# Comprobaciones
txt = "\n".join(p.text for p in docx.Document(sal).paragraphs)
for marca in ["Pegar aquí", "Debe verse", "[entorno]", "[fecha]", "Completar tras la corrida", "Añadir aquí"]:
    assert marca not in txt, f"quedó la marca: {marca}"
print("OK", sal, "imágenes:", len(docx.Document(sal).inline_shapes))
