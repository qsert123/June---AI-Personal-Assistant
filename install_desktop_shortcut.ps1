# JUNE — Desktop shortcut installer
# Creates a clickable JUNE icon on your Windows desktop.
# Double-click it to open the JUNE chat window.

$ErrorActionPreference = "Stop"

$appDir = (Get-Item "D:\MCP_project\mcp-assistant").FullName
$pywExe = Join-Path $appDir ".venv\Scripts\pythonw.exe"
$juneGui = Join-Path $appDir "june_gui.py"
$icon = Join-Path $appDir "june.ico"
$desktop = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktop "JUNE.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pywExe
$shortcut.Arguments = """$juneGui"""
$shortcut.WorkingDirectory = $appDir
$shortcut.IconLocation = "$icon,0"
$shortcut.Description = "JUNE - Local MCP Assistant"
$shortcut.Save()

Write-Host "JUNE desktop shortcut created:" $shortcutPath
Write-Host "Double-click 'JUNE' on your desktop to open the app."
