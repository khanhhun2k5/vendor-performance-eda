# Recompile and apply the visual to the existing report only.
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
    $env:PYTHONUTF8='1'
    $target=(Resolve-Path ../Desktop/Vendor.pbip).Path
    $open=Get-CimInstance Win32_Process -Filter "Name='PBIDesktop.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($target) }
    if($open){ throw 'Save and close Vendor.pbip before rebuilding to avoid overwriting edits.' }
    & "$PSScriptRoot/package.ps1"
    foreach($script in 'build.py','test_parity.py','project.py','test_pages.py','../Desktop/validate.py'){
        python $script
        if ($LASTEXITCODE -ne 0){throw "Failed: $script"}
    }
} finally {
    Pop-Location
}
