# Arranca la API de Plataforma Docente contra Neon, leyendo backend\.env
# Uso (desde cualquier carpeta):
#   powershell -ExecutionPolicy Bypass -File E:\Juan_Ciclo_2026\tallerintegrador\Plataforma_Docente_backend\backend\arrancar-backend.ps1
#
# Por que existe: el backend NO lee el archivo .env por su cuenta (no usa dotenv).
# Solo ve variables de entorno de la ventana. Sin esto arranca con SQLite (demo.db)
# y el login responde 503 "No se pudo guardar ni consultar".

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# 1. Quitar el "modo de edicion rapida" de esta ventana (un clic ya no la congela)
try {
    Add-Type -Namespace PD -Name Consola -MemberDefinition @'
[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int h);
[DllImport("kernel32.dll")] public static extern bool GetConsoleMode(IntPtr h, out uint m);
[DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m);
'@
    $h = [PD.Consola]::GetStdHandle(-10)
    [uint32]$m = 0
    [void][PD.Consola]::GetConsoleMode($h, [ref]$m)
    [void][PD.Consola]::SetConsoleMode($h, (($m -band (-bnot 0x40)) -bor 0x80))
    Write-Host "[1/4] Modo de edicion rapida desactivado en esta ventana." -ForegroundColor Green
} catch {
    Write-Host "[1/4] No se pudo desactivar el modo de edicion rapida. No hagas clic dentro de esta ventana." -ForegroundColor Yellow
}

# 2. Cargar backend\.env en las variables de entorno de esta ventana
$envFile = Join-Path $PSScriptRoot ".env"
if (-not (Test-Path $envFile)) { Write-Host "No existe $envFile" -ForegroundColor Red; exit 1 }
foreach ($raw in Get-Content $envFile) {
    $line = $raw.Trim()
    if ($line -eq "" -or $line.StartsWith("#")) { continue }
    $i = $line.IndexOf("=")
    if ($i -lt 1) { continue }
    $name  = $line.Substring(0, $i).Trim()
    $value = $line.Substring($i + 1)
    $value = ($value -replace '\s+#.*$', '').Trim().Trim('"').Trim("'")
    Set-Item -Path "Env:$name" -Value $value
}

# Valores fijos de la corrida reproducible (pisan lo que diga el .env)
$env:LLM_PROVIDER         = "rules"
$env:LLM_TEMPERATURE      = "0"
$env:DEMO_CATALOG         = "false"
$env:TOPIC_SEARCH_ENABLED = "true"
$env:CORS_ALLOWED_ORIGINS = "http://localhost:5173,http://localhost:5199"

if (-not $env:DATABASE_URL -or $env:DATABASE_URL.StartsWith("sqlite")) {
    Write-Host "DATABASE_URL vacia o SQLite en .env. Pega la cadena de Neon en backend\.env" -ForegroundColor Red
    exit 1
}
$dbHost = ([uri]($env:DATABASE_URL -replace '^postgres(ql)?://', 'http://')).Host
Write-Host "[2/4] .env cargado. Base: $dbHost" -ForegroundColor Green
if (-not $env:BOOTSTRAP_TEACHER_EMAIL) {
    Write-Host "      Aviso: BOOTSTRAP_TEACHER_EMAIL vacio; la cuenta de prueba no se sembrara sola." -ForegroundColor Yellow
} else {
    Write-Host "      Cuenta sembrada al arrancar: $($env:BOOTSTRAP_TEACHER_EMAIL)" -ForegroundColor Green
}

# 3. Comprobar la conexion a Neon ANTES de arrancar (con el mismo Python de uvicorn)
$uv = (Get-Command uvicorn -ErrorAction SilentlyContinue)
if (-not $uv) { Write-Host "No encuentro uvicorn. Activa el entorno: .\.venv\Scripts\Activate.ps1" -ForegroundColor Red; exit 1 }
$scripts = Split-Path $uv.Source
$py = Join-Path $scripts "python.exe"
if (-not (Test-Path $py)) { $py = Join-Path (Split-Path $scripts) "python.exe" }
if (-not (Test-Path $py)) { $py = "python" }

$check = Join-Path $env:TEMP "pd_check_db.py"
@'
import os, sys
from sqlalchemy import create_engine, text
url = os.environ["DATABASE_URL"]
for p in ("postgres://", "postgresql://"):
    if url.startswith(p):
        url = "postgresql+psycopg://" + url[len(p):]
        break
try:
    eng = create_engine(url, connect_args={"prepare_threshold": None, "connect_timeout": 20})
    with eng.connect() as c:
        tablas = c.execute(text("select count(*) from pg_tables where schemaname='public'")).scalar()
        vector = c.execute(text("select count(*) from pg_extension where extname='vector'")).scalar()
        usuarios = c.execute(text("select count(*) from ep002_usuarios")).scalar()
except Exception as e:
    print("FALLO DE CONEXION: " + type(e).__name__ + ": " + (str(e).splitlines() or [""])[0])
    sys.exit(1)
print("OK Neon: %s tablas, pgvector %s, %s usuarios" % (tablas, "activo" if vector else "NO ACTIVO", usuarios))
'@ | Set-Content -Path $check -Encoding ASCII

Write-Host "[3/4] Probando la conexion a Neon (puede tardar si estaba dormida)..."
& $py $check
if ($LASTEXITCODE -ne 0) {
    Write-Host "No arranco la API: la base no responde. Mira el mensaje de arriba." -ForegroundColor Red
    exit 1
}

# 4. Arrancar la API
Write-Host "[4/4] Arrancando la API en http://127.0.0.1:8000 (Ctrl+C para parar)" -ForegroundColor Green
$ErrorActionPreference = "Continue"
& uvicorn platform5e.main:app --port 8000
