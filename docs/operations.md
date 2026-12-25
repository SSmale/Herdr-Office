# Operations

## Windows node: `hc machine add` says `hc_missing`

Cause (checked over ssh, 2026-12-25): the login shell of the Windows 11 machine is `cmd.exe`
(`echo %COMSPEC%` prints `C:\WINDOWS\system32\cmd.exe`). There `command -v hc` fails with
`'command' is not recognized as an internal or external command`, while `where hc` finds the
WinGet install of `hc` and `hc --version` prints `hc 0.1.23`. So `hc` is on the PATH; a POSIX
`command -v hc` probe cannot run in cmd.exe. `bash.exe` on that machine is only the WSL launcher
(`C:\Windows\System32\bash.exe`), not a POSIX shell on the Windows PATH.

Check it yourself (write `<user>@<host>`, never the real ones into a file):

1. `ssh -o BatchMode=yes <user>@<host> "echo %COMSPEC%"` shows cmd.exe.
2. `ssh ... "command -v hc"` fails, `ssh ... "where hc"` and `ssh ... "hc --version"` work.

Fix: not found in the factory. The probe is inside `hc`; if `hc machine add` still answers
`hc_missing`, it needs a change in `hc` (to-do for the hc maintainers). Workarounds to try, each
reversible: install Git for Windows and make its `sh.exe` the ssh login shell
(`New-ItemProperty -Path HKLM:\SOFTWARE\OpenSSH -Name DefaultShell -Value "C:\Program Files\Git\usr\bin\sh.exe" -Force`
in an admin PowerShell; undo with `Remove-ItemProperty -Path HKLM:\SOFTWARE\OpenSSH -Name DefaultShell`).

State on 2026-12-25: `hc machine ls` already shows `win1` connected over
`ssh -o BatchMode=yes <user>@<host>` (hc 0.1.23); what changed on the machine to allow it is not recorded.
