param(
    [ValidateRange(1,65535)][int]$Port = 8501,
    [switch]$ShareLAN
)
$ErrorActionPreference = 'Stop'
$pythonPath = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Buat environment pada folder dashboard: python -m venv .venv; lalu ./.venv/Scripts/python.exe -m pip install -r requirements.txt'
}
$listenAddress = if ($ShareLAN) { '0.0.0.0' } else { '127.0.0.1' }
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($ShareLAN) {
        Write-Output "Rekan satu jaringan membuka http://<IPv4-komputer-ini>:$Port"
    }
    & $pythonPath -m streamlit run app.py --server.address $listenAddress --server.port $Port --server.headless true
}
finally { Pop-Location }
