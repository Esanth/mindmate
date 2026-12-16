# One-step deploy of MindMate to PythonAnywhere.
# Run:  powershell -ExecutionPolicy Bypass -File D:\Cook\mindmate\deploy\deploy.ps1
# Secrets are typed at hidden prompts (right-click or Ctrl+V pastes) and are never saved on this computer.
# Email settings saved on the server are kept unless you choose to change them.

$ErrorActionPreference = "Stop"
function Read-Secret($prompt) {
    $s = Read-Host -AsSecureString $prompt
    return ([System.Net.NetworkCredential]::new('', $s).Password).Trim()
}

Write-Host ""
Write-Host "MindMate deploy" -ForegroundColor Cyan
Write-Host "Paste each value once, then press Enter. Hidden values show as stars."
Write-Host ""

$env:PA_USERNAME = "mindmate"
$env:PA_API_TOKEN = Read-Secret "PythonAnywhere API token"
$pyArgs = @()
$change = (Read-Host "Set up or change the Gmail account for emails? (y/N)").Trim().ToLower()
if ($change -eq "y") {
    $env:GMAIL_ADDRESS = (Read-Host "Gmail address to send from").Trim()
    $env:GMAIL_APP_PASSWORD = (Read-Secret "Google app password (16 letters)") -replace '\s', ''
    $pyArgs = @("--email")
}
Write-Host ("Token: {0} characters (should be 40)." -f $env:PA_API_TOKEN.Length)

try {
    python "$PSScriptRoot\deploy_pythonanywhere.py" @pyArgs
} finally {
    Remove-Item Env:PA_API_TOKEN, Env:GMAIL_APP_PASSWORD, Env:GMAIL_ADDRESS -ErrorAction SilentlyContinue
}
