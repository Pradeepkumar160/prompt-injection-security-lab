# ============================================================
# Prompt Injection Security Lab - PowerShell Setup Script
# Run this from the project root: .\setup.ps1
# ============================================================

param(
    [switch]$SkipInstall,
    [switch]$TestOnly,
    [switch]$SetKey
)

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir  = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$VenvDir     = Join-Path $ProjectRoot "venv"
$EnvFile     = Join-Path $BackendDir ".env"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   Prompt Injection Security Lab - Setup Script"            -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# ── Helper Functions ──────────────────────────────────────────────────────────

function Write-Step($msg) {
    Write-Host "`n[STEP] $msg" -ForegroundColor Yellow
}

function Write-OK($msg) {
    Write-Host "  [OK] $msg" -ForegroundColor Green
}

function Write-Warn($msg) {
    Write-Host " [WARN] $msg" -ForegroundColor DarkYellow
}

function Write-Fail($msg) {
    Write-Host " [FAIL] $msg" -ForegroundColor Red
}

# ── Check Python ──────────────────────────────────────────────────────────────

Write-Step "Checking Python installation..."
try {
    $pyver = python --version 2>&1
    Write-OK "Found: $pyver"
} catch {
    Write-Fail "Python not found. Install Python 3.11+ from https://python.org"
    exit 1
}

# ── OpenAI Key Setup ──────────────────────────────────────────────────────────

if ($SetKey) {
    Write-Step "Setting OpenAI API Key..."
    $key = Read-Host "Enter your OpenAI API key (leave blank to skip)"
    if ($key) {
        $envContent = "OPENAI_API_KEY=$key`nOPENAI_MODEL=gpt-3.5-turbo`nLOG_LEVEL=INFO`nDEMO_MODE=false"
        Set-Content -Path $EnvFile -Value $envContent
        Write-OK "API key saved to backend/.env"
    } else {
        Write-Warn "Skipped. App will run in demo mode without real AI responses."
    }
}

# ── Create .env if missing ────────────────────────────────────────────────────

if (-not (Test-Path $EnvFile)) {
    Write-Step "Creating default .env file (demo mode)..."
    $envContent = "OPENAI_API_KEY=`nOPENAI_MODEL=gpt-3.5-turbo`nLOG_LEVEL=INFO`nDEMO_MODE=true"
    Set-Content -Path $EnvFile -Value $envContent
    Write-OK "Created backend/.env (demo mode, no OpenAI key)"
}

# ── Install Dependencies ──────────────────────────────────────────────────────

if (-not $SkipInstall) {
    Write-Step "Setting up Python virtual environment..."

    if (-not (Test-Path $VenvDir)) {
        python -m venv $VenvDir
        Write-OK "Virtual environment created at ./venv"
    } else {
        Write-OK "Virtual environment already exists"
    }

    Write-Step "Installing Python dependencies..."
    $pip = Join-Path $VenvDir "Scripts\pip.exe"
    & $pip install --upgrade pip -q
    & $pip install -r (Join-Path $BackendDir "requirements.txt")

    if ($LASTEXITCODE -ne 0) {
        Write-Fail "pip install failed. Check your internet connection."
        exit 1
    }
    Write-OK "All dependencies installed"
}

# ── Run Tests ─────────────────────────────────────────────────────────────────

Write-Step "Running tests..."
$python = Join-Path $VenvDir "Scripts\python.exe"
& $python (Join-Path $ProjectRoot "tests\test_all.py")

if ($LASTEXITCODE -ne 0) {
    Write-Fail "Some tests failed. Check output above."
} else {
    Write-OK "All tests passed!"
}

if ($TestOnly) { exit 0 }

# ── Launch Application ────────────────────────────────────────────────────────

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "   Starting the Application"                                  -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Backend API  : http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs     : http://localhost:8000/docs" -ForegroundColor White
Write-Host "  Frontend     : Open frontend/index.html in your browser" -ForegroundColor White
Write-Host "                 (or run: python -m http.server 8001 in ./frontend)" -ForegroundColor DarkGray
Write-Host ""
Write-Host "  Press Ctrl+C to stop the server" -ForegroundColor DarkGray
Write-Host ""

# Start frontend server in background
$frontendJob = Start-Job -ScriptBlock {
    param($dir)
    Set-Location $dir
    python -m http.server 8001 2>&1
} -ArgumentList $FrontendDir

Write-OK "Frontend server started on http://localhost:8001"

# Small delay then open browser
Start-Sleep -Seconds 2
try {
    Start-Process "http://localhost:8001"
    Write-OK "Browser opened to frontend"
} catch {
    Write-Warn "Could not auto-open browser. Navigate to http://localhost:8001 manually."
}

# Start backend (foreground — blocks until Ctrl+C)
Write-Step "Starting FastAPI backend..."
Set-Location $BackendDir
& $python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Cleanup on exit
Stop-Job $frontendJob -ErrorAction SilentlyContinue
Remove-Job $frontendJob -ErrorAction SilentlyContinue
Write-Host "`nShutdown complete." -ForegroundColor DarkGray
