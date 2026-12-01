$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$runtimeDir = Join-Path $project 'llama_runtime'
$modelDir = Join-Path $project 'models'
$runtimeZip = Join-Path $env:TEMP 'niko-llama-b12549-win-cpu-x64.zip'
$runtimePart = "$runtimeZip.partial"
$modelPath = Join-Path $modelDir 'Qwen_Qwen3-1.7B-Q4_K_M.gguf'
$modelPart = "$modelPath.partial"

New-Item -ItemType Directory -Force -Path $runtimeDir, $modelDir | Out-Null

function Download-File($url, $destination) {
    $curlArgs = @('--location', '--fail', '--retry', '5', '--retry-delay', '2', '--output', $destination)
    if (Test-Path -LiteralPath $destination) {
        $curlArgs += @('--continue-at', '-')
    }
    $curlArgs += $url
    & curl.exe @curlArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Download paused or failed. Run this setup file again to resume."
    }
}

try {
    if (-not (Test-Path -LiteralPath (Join-Path $runtimeDir 'llama-server.exe'))) {
        Write-Host 'Downloading the free local CPU runtime (about 25 MB)...' -ForegroundColor Cyan
        Download-File 'https://github.com/ggml-org/llama.cpp/releases/download/b12549/llama-b12549-bin-win-cpu-x64.zip' $runtimePart
        $hash = (Get-FileHash -LiteralPath $runtimePart -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -ne '6b9b1783cb9c910d611579558a2c7ac554772f92a177ba6ca3941cefd05b5270') {
            Remove-Item -LiteralPath $runtimePart -Force
            throw 'The runtime download did not pass its safety check. Please run setup again.'
        }
        Expand-Archive -LiteralPath $runtimePart -DestinationPath $runtimeDir -Force
        Remove-Item -LiteralPath $runtimePart -Force
        Remove-Item -LiteralPath $runtimeZip -Force -ErrorAction SilentlyContinue
        if (-not (Test-Path -LiteralPath (Join-Path $runtimeDir 'llama-server.exe'))) {
            throw 'The downloaded runtime did not contain llama-server.exe.'
        }
    }

    if (-not (Test-Path -LiteralPath $modelPath)) {
        Write-Host 'Downloading the free English chat model (about 1.28 GB)...' -ForegroundColor Cyan
        Download-File 'https://huggingface.co/bartowski/Qwen_Qwen3-1.7B-GGUF/resolve/main/Qwen_Qwen3-1.7B-Q4_K_M.gguf' $modelPart
        $hash = (Get-FileHash -LiteralPath $modelPart -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($hash -ne '72c5c3cb38fa32d5256e2fe30d03e7a64c6c79e668ad84057e3bd66e250b24fb') {
            Remove-Item -LiteralPath $modelPart -Force
            throw 'The model download did not pass its safety check. Please run setup again.'
        }
        Move-Item -LiteralPath $modelPart -Destination $modelPath -Force
    }

    Write-Host 'Setup complete. Double-click Start Niko.bat to chat.' -ForegroundColor Green
}
catch {
    Write-Host $_.Exception.Message -ForegroundColor Red
    exit 1
}
