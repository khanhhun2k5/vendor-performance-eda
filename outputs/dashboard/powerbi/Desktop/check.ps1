param([int]$Port)
$ErrorActionPreference='Stop'
[void][Reflection.Assembly]::LoadFrom("D:\Program Files\Microsoft Power BI Desktop\bin\Microsoft.PowerBI.AdomdClient.dll")
$conn=New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$conn.Open()
$cmd=$conn.CreateCommand()
$spec=Get-Content "$PSScriptRoot/Vendor.SemanticModel/model.bim" -Raw -Encoding UTF8 | ConvertFrom-Json
$measures=($spec.model.tables | Where-Object name -eq Sales).measures
$cols=($measures | ForEach-Object {'"'+$_.name+'",['+$_.name+']'}) -join ','
foreach($query in @("EVALUATE ROW($cols)","EVALUATE SUMMARIZECOLUMNS('Month'[Quý],""Doanh thu"",[Doanh thu],""Lead"",[Lead time P90],""Biên"",[Biên lợi nhuận])")){
 $cmd.CommandText=$query
 $r=$cmd.ExecuteReader()
 while($r.Read()){for($i=0;$i -lt [math]::Min(39,$r.FieldCount);$i++){"$($r.GetName($i)) $($r.GetValue($i))"}}
 $r.Close()
}
$conn.Close()
