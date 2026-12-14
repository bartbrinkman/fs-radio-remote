# Starts the bridge (without a window) when you log in to Windows. -Remove takes it away again.
param([switch]$Remove)
$root = Split-Path -Parent $PSScriptRoot
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'fs-radio-remote bridge.lnk'
if ($Remove) { Remove-Item $lnk -ErrorAction SilentlyContinue; "Removed $lnk"; return }
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$s.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
$s.Arguments = '"' + (Join-Path $PSScriptRoot 'run-hidden.vbs') + '"'
$s.WorkingDirectory = $root
$s.Description = 'fs-radio-remote bridge'
$s.Save()
"Created $lnk"
