I have corrected the string interpolation syntax errors in upload_to_wokwi.ps1.

Summary of Fixes
PowerShell Scope Colon Interpolation:
In PowerShell, $variable:text treats the colon as a scope modifier (e.g. $env:, $global:).
Replaced $hostIp:$port with explicit subexpression interpolation $($hostIp):$($port) at lines 25 and 33:
powershell
Write-Host "Connecting to Wokwi simulator at $($hostIp):$($port)..." -ForegroundColor Cyan
powershell
Write-Host "ERROR: Could not connect to Wokwi simulator at $($hostIp):$($port)." -ForegroundColor Red
Command String Delimitation:
Ensured all nested variables in the MicroPython payload string (line 64) are explicitly delimited with $($file) and $($b64):
powershell
$pyCmd = "import ubinascii; f=open('$($file)','wb'); f.write(ubinascii.a2b_base64('$($b64)')); f.close()`r`n"
Syntax Verification:
Validated the entire file with PowerShell's language parser ([System.Management.Automation.Language.Parser]::ParseFile); confirmed 0 syntax or parser errors.
Verified that running powershell -ExecutionPolicy Bypass -File .\upload_to_wokwi.ps1 executes cleanly and outputs the connection status prompt as expected. No application code was altered.