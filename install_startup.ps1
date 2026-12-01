# JUNE — Install auto-start on laptop logon
# Run this once (as your user). It creates a Windows Task Scheduler task
# named "JUNE" that launches the app every time you sign in.

$ErrorActionPreference = "Stop"

$appDir = (Get-Item "D:\MCP_project\mcp-assistant").FullName
$pywExe = Join-Path $appDir ".venv\Scripts\pythonw.exe"
$juneGui = Join-Path $appDir "june_gui.py"

$taskName = "JUNE"
$action = New-ScheduledTaskAction -Execute $pywExe -Argument $juneGui -WorkingDirectory $appDir
$trigger = New-ScheduledTaskTrigger -AtLogOn
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
$task = New-ScheduledTask -Action $action -Trigger $trigger -Principal $principal -Settings $settings

Register-ScheduledTask -TaskName $taskName -InputObject $task -Force
Write-Host "JUNE auto-start installed. It will launch every time you log on."
Write-Host "To remove: Unregister-ScheduledTask -TaskName 'JUNE' -Confirm"
