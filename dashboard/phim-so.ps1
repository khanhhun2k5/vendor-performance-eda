# Phím số chuyển trang cho báo cáo KhoDuLieu trong Power BI Desktop.
# Chạy:  powershell -ExecutionPolicy Bypass -File dashboard\phim-so.ps1        Dừng: Ctrl + C hoặc đóng cửa sổ này.
# 1 đến 8: chuyển trang theo thứ tự thanh menu.  0: đổi nền sáng, tối.
# Phím chỉ có tác dụng khi cửa sổ báo cáo đang ở trước và con trỏ không nằm trong ô nhập.
param([string]$Ten = "KhoDuLieu")
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class PhimSo {
  [StructLayout(LayoutKind.Sequential)] struct MSG {
    public IntPtr hwnd;
    public uint message;
    public UIntPtr wParam;
    public IntPtr lParam;
    public uint time;
    public int x, y;
    public uint privateData;
  }
  [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h, int id, uint mod, uint vk);
  [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h, int id);
  [DllImport("user32.dll")] static extern bool PeekMessage(out MSG m, IntPtr h, uint a, uint b, uint r);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  static bool on;
  public static void Set(bool v) {                       // phím ở hàng số và bàn phím số
    if (v == on) return; on = v;
    for (int i = 0; i <= 8; i++) foreach (int k in new[] { 0x30, 0x60 })
      if (v) RegisterHotKey(IntPtr.Zero, k + i, 0x4000, (uint)(k + i)); else UnregisterHotKey(IntPtr.Zero, k + i); }
  public static int Next() { MSG m; return PeekMessage(out m, IntPtr.Zero, 0x312, 0x312, 1) ? (int)(m.wParam.ToUInt64() & 0x0F) : -1; }
  public static string Title(IntPtr h) { var s = new StringBuilder(300); GetWindowText(h, s, 300); return s.ToString(); }
  public static int Pid(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return (int)p; }
}
"@
$Trang = "Quản trị tồn kho chuỗi bán lẻ đồ uống", "D1. Thu mua và nhà cung cấp", "D2. Cước nhập hàng và công nợ AP", "D3. Quản trị tồn kho",
         "D4. Sức bán và biên lợi nhuận", "Cảnh báo cần xử lý", "Readme", "Phím tắt"
$DuoiToi = ", nền tối"
$AE = [Windows.Automation.AutomationElement]; $Loai = [Windows.Automation.ControlType]; $Chon = [Windows.Automation.SelectionItemPattern]
$LaTab = New-Object Windows.Automation.PropertyCondition($AE::ControlTypeProperty, $Loai::TabItem)

function Get-ReportWindow {
    $h = [PhimSo]::GetForegroundWindow()
    if ([PhimSo]::Title($h) -notlike "$Ten*") { return [IntPtr]::Zero }
    $p = Get-Process -Id ([PhimSo]::Pid($h)) -ErrorAction SilentlyContinue
    if ($p -and $p.ProcessName -eq "PBIDesktop") { $h } else { [IntPtr]::Zero }
}
function Test-Typing { try { $AE::FocusedElement.Current.ControlType -in $Loai::Edit, $Loai::ComboBox } catch { $true } }
function Select-ReportPage([IntPtr]$h, [int]$so) {
    $tabs = @($AE::FromHandle($h).FindAll([Windows.Automation.TreeScope]::Descendants, $LaTab) | ForEach-Object {
        $q = $null
        if ($_.TryGetCurrentPattern($Chon::Pattern, [ref]$q)) { [pscustomobject]@{ Ten = $_.Current.Name.Trim(); Nut = $q; Mo = $q.Current.IsSelected } } })
    $toi = [bool]($tabs | Where-Object { $_.Mo -and $_.Ten.EndsWith($DuoiToi) })
    if ($so -eq 0) {
        $goc = $Trang | Where-Object { $t = $_; $tabs | Where-Object { $_.Mo -and ($_.Ten.EndsWith($t) -or $_.Ten.EndsWith($t + $DuoiToi)) } } | Select-Object -First 1
        if (-not $goc) { return }                          # trang chi tiết: giữ nguyên nền
        $toi = -not $toi
    } else { $goc = $Trang[$so - 1] }
    $dich = $goc + $(if ($toi) { $DuoiToi } else { "" })
    $tab = $tabs | Where-Object { $_.Ten.EndsWith($dich) } | Select-Object -First 1
    if ($tab) { $tab.Nut.Select(); Write-Host "$so  $dich" } else { Write-Host "Không thấy trang: $dich" }
}

Write-Host "Phím số cho $Ten đang chạy. 1 đến 8: chuyển trang, 0: đổi nền. Ctrl + C để dừng."
try {
    while ($true) {
        $h = Get-ReportWindow
        [PhimSo]::Set($h -ne [IntPtr]::Zero -and -not (Test-Typing))
        $so = [PhimSo]::Next()
        if ($so -ge 0 -and $h -ne [IntPtr]::Zero) { try { Select-ReportPage $h $so } catch { Write-Host "Chưa chuyển được trang, bấm lại: $($_.Exception.Message)" } }
        Start-Sleep -Milliseconds 120
    }
} finally { [PhimSo]::Set($false) }
