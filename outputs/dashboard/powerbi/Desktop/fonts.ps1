Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class VendorFonts {
[DllImport("gdi32.dll",CharSet=CharSet.Unicode)] public static extern int AddFontResource(string path);
[DllImport("user32.dll")] public static extern IntPtr SendNotifyMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
}
"@
$dir="$env:LOCALAPPDATA\Microsoft\Windows\Fonts"
New-Item -ItemType Directory -Force $dir | Out-Null
foreach($w in 'Regular','Bold','Medium','SemiBold'){
 $file="BeVietnamPro-$w.ttf"
 $dest=Join-Path $dir $file
 if(!(Test-Path -LiteralPath $dest)){
  Copy-Item -LiteralPath "$PSScriptRoot\fonts\$file" -Destination $dest
  New-ItemProperty 'HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts' -Name "Be Vietnam Pro $w (TrueType)" -Value $dest -PropertyType String
  [VendorFonts]::AddFontResource($dest)
 }
}
[VendorFonts]::SendNotifyMessage([IntPtr]65535,29,[IntPtr]::Zero,[IntPtr]::Zero)
