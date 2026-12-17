# GUI 证据/自动化工具：以「用户手动操作」同等方式操作嘉立创EDA官方 UI。
# 仅用于自有测试窗口；截图存证。用法：. .\scripts\gui_tools.ps1
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Gui {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L,T,R,B; }
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, IntPtr e);
  public static void Click(int x, int y){ SetCursorPos(x,y); mouse_event(0x0002,0,0,0,IntPtr.Zero); mouse_event(0x0004,0,0,0,IntPtr.Zero); }
  public static void DblClick(int x, int y){ SetCursorPos(x,y); mouse_event(0x0002,0,0,0,IntPtr.Zero); mouse_event(0x0004,0,0,0,IntPtr.Zero); System.Threading.Thread.Sleep(60); mouse_event(0x0002,0,0,0,IntPtr.Zero); mouse_event(0x0004,0,0,0,IntPtr.Zero); }
  public static void Move(int x, int y){ SetCursorPos(x,y); }
}
"@
Add-Type -AssemblyName System.Drawing

function Focus-Window([IntPtr]$h) {
	[void][Gui]::ShowWindow($h, 9)
	[void][Gui]::SetForegroundWindow($h)
	Start-Sleep -Milliseconds 500
}

function Capture-Window([IntPtr]$h, [string]$out) {
	$r = New-Object Gui+RECT
	[void][Gui]::GetWindowRect($h, [ref]$r)
	$w = $r.R - $r.L; $hh = $r.B - $r.T
	$bmp = New-Object System.Drawing.Bitmap $w, $hh
	$g = [System.Drawing.Graphics]::FromImage($bmp)
	$g.CopyFromScreen($r.L, $r.T, 0, 0, (New-Object System.Drawing.Size $w, $hh))
	$dir = Split-Path $out -Parent
	if ($dir) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }
	$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Png)
	$g.Dispose(); $bmp.Dispose()
	Write-Host "captured $out ($w x $hh) rect=$($r.L),$($r.T)"
}

function Click-Window([IntPtr]$h, [int]$x, [int]$y) {
	$r = New-Object Gui+RECT
	[void][Gui]::GetWindowRect($h, [ref]$r)
	[Gui]::Click($r.L + $x, $r.T + $y)
	Write-Host "clicked window-relative ($x,$y) -> screen ($($r.L+$x),$($r.T+$y))"
}