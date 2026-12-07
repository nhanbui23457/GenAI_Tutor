param(
    [ValidateRange(2, 60)]
    [int]$IntervalSeconds = 5
)

$ErrorActionPreference = 'Stop'
$launcher = Join-Path $PSScriptRoot 'start-web.ps1'
$logDirectory = Join-Path $env:TEMP 'GenAI_Tutor'
$logFile = Join-Path $logDirectory 'autostart.log'
$lastError = ''
$lastLoggedAt = [datetime]::MinValue

New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null

function Test-Endpoint([string]$url) {
    try {
        $null = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
        return $true
    } catch {
        return $false
    }
}

while ($true) {
    $ollamaReady = Test-Endpoint 'http://127.0.0.1:11434/api/tags'
    $backendReady = Test-Endpoint 'http://127.0.0.1:8000/health'
    $frontendReady = Test-Endpoint 'http://127.0.0.1:5173/'

    if (-not ($ollamaReady -and $backendReady -and $frontendReady)) {
        try {
            & $launcher -NoBrowser | Out-Null
            $lastError = ''
        } catch {
            $message = $_.Exception.Message
            if ($message -ne $lastError -or ((Get-Date) - $lastLoggedAt) -gt (New-TimeSpan -Minutes 5)) {
                Add-Content -LiteralPath $logFile -Value "$(Get-Date -Format o) $message"
                $lastError = $message
                $lastLoggedAt = Get-Date
            }
        }
    }

    Start-Sleep -Seconds $IntervalSeconds
}
