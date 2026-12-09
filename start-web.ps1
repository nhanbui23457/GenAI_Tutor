param(
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$backend = Join-Path $project 'backend'
$frontend = Join-Path $project 'frontend'
$ollama = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
$python = Join-Path $backend '.venv\Scripts\python.exe'
$envFile = Join-Path $backend '.env'
$logDirectory = Join-Path $env:TEMP 'GenAI_Tutor'

if (-not (Test-Path -LiteralPath $ollama)) {
    throw 'Chưa tìm thấy Ollama. Hãy cài Ollama trên máy trước.'
}
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Chưa tìm thấy backend\.venv. Hãy tạo môi trường Python và cài requirements.txt trước.'
}
if (-not (Test-Path -LiteralPath (Join-Path $frontend 'node_modules\vite'))) {
    throw 'Chưa tìm thấy frontend\node_modules. Hãy chạy npm install trong thư mục frontend trước.'
}
if (-not (Test-Path -LiteralPath $envFile)) {
    throw 'Chưa tìm thấy backend\.env.'
}

$configuration = Get-Content -LiteralPath $envFile -Raw
if ($configuration -notmatch '(?m)^\s*TUTOR_PROVIDER\s*=\s*ollama\s*$' -or
    $configuration -notmatch '(?m)^\s*FREE_CHAT_GENERAL_AI_ENABLED\s*=\s*true\s*$') {
    throw 'Backend chưa bật TUTOR_PROVIDER=ollama và FREE_CHAT_GENERAL_AI_ENABLED=true trong .env.'
}
$modelMatch = [regex]::Match($configuration, '(?m)^\s*OLLAMA_MODEL\s*=\s*([^\s#]+)')
$model = if ($modelMatch.Success) { $modelMatch.Groups[1].Value } else { 'qwen2.5:3b' }

function Test-Endpoint([string]$url) {
    try {
        $null = Invoke-RestMethod -Uri $url -TimeoutSec 2
        return $true
    } catch {
        return $false
    }
}

function Start-ServiceIfNeeded(
    [string]$name,
    [string]$url,
    [string]$executable,
    [string[]]$arguments,
    [string]$workingDirectory,
    [int]$timeoutSeconds
) {
    if (Test-Endpoint $url) {
        Write-Host "${name}: đã chạy."
        return
    }

    New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
    $runId = [guid]::NewGuid().ToString('N').Substring(0, 8)
    $stdout = Join-Path $logDirectory "$name-$runId-out.log"
    $stderr = Join-Path $logDirectory "$name-$runId-error.log"
    $process = Start-Process -FilePath $executable -ArgumentList $arguments `
        -WorkingDirectory $workingDirectory -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput $stdout -RedirectStandardError $stderr

    $deadline = (Get-Date).AddSeconds($timeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-Endpoint $url) {
            Write-Host "${name}: đã sẵn sàng."
            return
        }
        $process.Refresh()
        if ($process.HasExited) { break }
        Start-Sleep -Seconds 1
    }
    throw "$name không khởi động được. Xem nhật ký: $stderr"
}

Start-ServiceIfNeeded 'Ollama' 'http://127.0.0.1:11434/api/tags' `
    $ollama @('serve') (Split-Path -Parent $ollama) 20

$models = (Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 5).models
if ($model -notin @($models | ForEach-Object { $_.name })) {
    throw "Ollama chưa có mô hình $model. Hãy chạy: ollama pull $model"
}

Start-ServiceIfNeeded 'Backend' 'http://127.0.0.1:8000/openapi.json' `
    $python @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000') $backend 45

$npm = (Get-Command npm.cmd -ErrorAction Stop).Source
$env:API_PROXY_TARGET = 'http://127.0.0.1:8000'
Start-ServiceIfNeeded 'Frontend' 'http://127.0.0.1:5173/' `
    $npm @('run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173', '--strictPort') $frontend 45

Write-Host 'Ollama, backend và frontend đã sẵn sàng: http://localhost:5173'
if (-not $NoBrowser) {
    Start-Process 'http://localhost:5173'
}
