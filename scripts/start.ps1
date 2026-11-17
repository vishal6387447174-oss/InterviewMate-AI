param([switch]$SkipInstall, [switch]$NoBrowser)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$runtimePath = Join-Path $projectRoot '.runtime'
New-Item -ItemType Directory -Path $runtimePath -Force | Out-Null
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
if (-not $nodeCommand) { throw 'Install Node.js 20.19+ or 22.12+, then run start.bat again.' }
if (-not (Test-Path -LiteralPath $pythonPath)) {
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        & uv venv .venv
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3 -m venv .venv
    } else {
        & python -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the environment. Install Python 3.11 or newer.' }
}
if (-not $SkipInstall) {
    Write-Host 'Installing backend dependencies...'
    if (Get-Command uv -ErrorAction SilentlyContinue) {
        & uv pip install --python $pythonPath -r backend/requirements.txt
    } else {
        & $pythonPath -m pip install -r backend/requirements.txt
    }
    if ($LASTEXITCODE -ne 0) { throw 'Backend installation failed. Check your internet connection.' }
    Push-Location -LiteralPath (Join-Path $projectRoot 'frontend')
    try {
        & npm.cmd install
        if ($LASTEXITCODE -ne 0) { throw 'Frontend installation failed. Check your internet connection.' }
    } finally { Pop-Location }
}
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot '.env'))) {
    Copy-Item -LiteralPath (Join-Path $projectRoot '.env.example') -Destination (Join-Path $projectRoot '.env')
}
foreach ($port in @(8000, 5173)) {
    $portProbe = New-Object System.Net.Sockets.TcpClient
    try {
        $portProbe.Connect('127.0.0.1', $port)
        throw "Port $port is already in use. Stop the existing server before starting InterviewMate AI."
    } catch [System.Net.Sockets.SocketException] {
        # Connection refused means the port is available.
    } finally { $portProbe.Dispose() }
}
$backendProcess = $null
$frontendProcess = $null
try {
    $backendProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000') -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimePath 'backend.log') -RedirectStandardError (Join-Path $runtimePath 'backend-error.log')
    $frontendProcess = Start-Process -FilePath $nodeCommand.Source -ArgumentList @('node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--strictPort') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $runtimePath 'frontend.log') -RedirectStandardError (Join-Path $runtimePath 'frontend-error.log')
    $ready = $false
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if ($backendProcess.HasExited -or $frontendProcess.HasExited) { throw 'A server could not start. See .runtime logs for details.' }
        try {
            Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 2 | Out-Null
            Invoke-WebRequest -Uri 'http://127.0.0.1:5173' -UseBasicParsing -TimeoutSec 2 | Out-Null
            $ready = $true
            break
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if (-not $ready) { throw 'Servers did not become ready. See .runtime logs for details.' }
    Write-Host ''
    Write-Host 'InterviewMate AI is running at http://127.0.0.1:5173' -ForegroundColor Green
    Write-Host 'API documentation: http://127.0.0.1:8000/docs'
    Write-Host 'Keep this window open. Press Ctrl+C to stop both servers.'
    if (-not $NoBrowser) { Start-Process 'http://127.0.0.1:5173' }
    while (-not $backendProcess.HasExited -and -not $frontendProcess.HasExited) { Start-Sleep -Seconds 1 }
} finally {
    if ($frontendProcess -and -not $frontendProcess.HasExited) { $frontendProcess.Kill() }
    if ($backendProcess -and -not $backendProcess.HasExited) { $backendProcess.Kill() }
}
