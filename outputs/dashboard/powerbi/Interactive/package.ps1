$ErrorActionPreference='Stop'
$pkg=Join-Path $env:TEMP 'VendorPbiTools'
New-Item -ItemType Directory -Force $pkg | Out-Null
Push-Location $pkg
try {
if(!(Test-Path node_modules/.bin/pbiviz.cmd)){
 npm.cmd install --no-audit --no-fund powerbi-visuals-tools@7.2.2 powerbi-visuals-api@5.11.1 typescript@5.5.4
}
$template='node_modules/powerbi-visuals-tools/templates/visuals/default'
Copy-Item "$template/tsconfig.json" .
Copy-Item -Recurse -Force "$template/assets" .
Copy-Item "$template/eslint.config.mjs" .
New-Item -ItemType Directory -Force src,style | Out-Null
Copy-Item "$PSScriptRoot/visual.ts" src/
Set-Content style/visual.less '/* CSS included in the visual */' -Encoding ASCII
Set-Content capabilities.json '{"dataRoles":[{"name":"Values","displayName":"Data","kind":"Measure"}],"dataViewMappings":[{"single":{"role":"Values"}}],"supportsKeyboardFocus":true,"supportsEmptyDataView":true,"supportsLandingPage":true,"privileges":[{"name":"ExportContent","essential":false}],"objects":{"dashboard": {"displayName": "Dashboard", "properties": {"start": {"displayName": "start", "type": {"text": true}}, "title": {"displayName": "title", "type": {"text": true}}, "header": {"displayName": "header", "type": {"text": true}}, "font": {"displayName": "font", "type": {"text": true}}}}}}' -Encoding ASCII
Set-Content pbiviz.json '{"visual":{"name":"vendorOlap","displayName":"Vendor Performance 2024","guid":"vendorOlapE49D730B6BD845078A0AC30A4DA27629","visualClassName":"Visual","version":"1.0.1.0","description":"Interactive local OLAP dashboard","supportUrl":"https://github.com/khanhhun2k5/vendor-performance-eda","gitHubUrl":""},"apiVersion":"5.11.1","author":{"name":"Vendor Performance","email":"vendor@example.invalid"},"assets":{"icon":"assets/icon.png"},"externalJS":null,"style":"style/visual.less","capabilities":"capabilities.json","dependencies":null,"stringResources":[]}' -Encoding ASCII
& ./node_modules/.bin/pbiviz.cmd package --no-stats --no-minify --skip-api
if ($LASTEXITCODE -ne 0){throw "pbiviz failed"}
Copy-Item dist/*.pbiviz "$PSScriptRoot/shell.zip" -Force
} finally { Pop-Location }

