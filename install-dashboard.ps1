param([switch]$Remove)
$ErrorActionPreference = "Stop"
$python = (Get-Command pythonw.exe).Source
$fs = New-Object -ComObject Scripting.FileSystemObject
$root = $fs.GetFolder($PSScriptRoot).ShortPath
$launcher = Join-Path $root 'dashboard.py'
$legacy = [Text.Encoding]::ASCII.GetString([Text.Encoding]::ASCII.GetBytes((Join-Path $PSScriptRoot 'dashboard.py')))
$shell = New-Object -ComObject WScript.Shell
foreach ($folder in 'Desktop','Startup') {
    $path = Join-Path ([Environment]::GetFolderPath($folder)) 'Vendor Performance 2024.lnk'
    $link = $shell.CreateShortcut($path)
    if ((Test-Path -LiteralPath $path) -and !$link.Arguments.Contains($launcher) -and
        !($link.TargetPath -eq $python -and $link.Arguments.Contains($legacy))) {
        throw "Shortcut already exists: $path"
    }
    if ($Remove) {
        if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
        continue
    }
    $link.TargetPath = $python
    $link.WorkingDirectory = $root
    $link.Arguments = '-X utf8 "' + $launcher + '"'
    if ($folder -eq 'Startup') { $link.Arguments += ' --background' }
    $link.Description = 'Vendor Performance 2024'
    $link.Save()
    $saved = $shell.CreateShortcut($path)
    if (!$saved.Arguments.Contains($launcher) -or !(Test-Path -LiteralPath $saved.WorkingDirectory)) {
        throw "Invalid shortcut: $path"
    }
    Write-Output $path
}
