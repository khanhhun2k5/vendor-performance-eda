# Open and process only this project's local Power BI Desktop model.
[CmdletBinding()]
param(
    [ValidateRange(1,65535)][int]$Port,
    [ValidateRange(1,900)][int]$TimeoutSeconds = 150,
    [string]$Desktop = 'D:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path -LiteralPath "$PSScriptRoot\Vendor.pbip").Path
$spec = Get-Content -Raw -Encoding UTF8 -LiteralPath "$PSScriptRoot\Vendor.SemanticModel\model.bim" | ConvertFrom-Json
$tables = @($spec.model.tables.name)
if (!$tables.Count) { throw 'Empty model definition.' }

if ($Port) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $Port | Select-Object -First 1
    $engine = Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess) AND Name='msmdsrv.exe'"
    if (!$engine) { throw 'Port does not belong to a local Analysis Services instance.' }
    $app = Get-CimInstance Win32_Process -Filter "ProcessId=$($engine.ParentProcessId) AND Name='PBIDesktop.exe'"
    if (!$app -or $app.CommandLine.IndexOf($project,[StringComparison]::OrdinalIgnoreCase) -lt 0) {
        throw "Port $Port is not from a Desktop session launched with $project"
    }
    $Desktop = $app.ExecutablePath
} else {
    $app = Start-Process -FilePath $Desktop -ArgumentList ('"' + $project + '"') -PassThru
    Write-Host "Desktop PID $($app.Id)"
}
$bin = Split-Path -Parent $Desktop
foreach ($dll in 'Microsoft.AnalysisServices.Server.Core','Microsoft.AnalysisServices.Server.Tabular','Microsoft.PowerBI.AdomdClient') {
    [void][Reflection.Assembly]::LoadFrom("$bin\$dll.dll")
}
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while (!$Port -and (Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    if ($app.HasExited) { throw 'Desktop exited before loading the project.' }
    $engine = Get-CimInstance Win32_Process -Filter "Name='msmdsrv.exe' AND ParentProcessId=$($app.Id)" | Select-Object -First 1
    if ($engine) {
        $listener = Get-NetTCPConnection -State Listen -OwningProcess $engine.ProcessId -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($listener) { $Port = $listener.LocalPort }
    }
}
if (!$Port) { throw 'Desktop did not start its local engine before timeout.' }
Write-Host "Local engine port $Port"
$server = New-Object Microsoft.AnalysisServices.Tabular.Server
try {
    do {
        Start-Sleep -Seconds 2
        if ($server.Connected) { $server.Disconnect() }
        $server.Connect("Data Source=localhost:$Port")
        if ($server.Databases.Count -eq 1) {
            $db = $server.Databases[0]
            $missing = @($tables | Where-Object { !$db.Model.Tables.ContainsName($_) })
            if (!$missing.Count) { break }
        }
        if ((Get-Date) -gt $deadline) { throw "Expected Vendor model not found on $Port." }
    } while ($true)
    Write-Host "Refreshing $($tables.Count) tables..."
    $db.Model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
    [void]$db.Model.SaveChanges()
    $conn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port;Initial Catalog=$($db.Name)")
    try {
        $conn.Open()
        $cmd = $conn.CreateCommand()
        foreach ($name in $tables) {
            $cmd.CommandText = "EVALUATE ROW(""Rows"", COUNTROWS('$($name.Replace("'","''"))'))"
            $reader = $cmd.ExecuteReader()
            try {
                if (!$reader.Read() -or $reader.IsDBNull(0) -or $reader.GetValue(0) -le 0) { throw "No data in $name" }
                Write-Host "$name = $($reader.GetValue(0))"
            } finally { $reader.Close() }
        }
    } finally { $conn.Dispose() }
    Write-Host 'Model verified. Save the project in Desktop to retain the local cache.'
} finally {
    if ($server.Connected) { $server.Disconnect() }
}
