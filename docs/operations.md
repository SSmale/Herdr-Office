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

## A second machine and an EC2 instance as remote floors (FA-078, steps not yet run)

Both are proven with a throwaway demo floor (the three-node demo's `alpha`, `beta` or `gamma`, see `demo/nodes-demo/README.md`):
no real project, token or secret goes to either machine. Write `<user>@<host>`, never the real ones into a file.

Steps, the same for a physical machine and for EC2:

1. On the machine: install `hc`, `git`, `python3` and the agent CLI the demo floor uses; log the agent in once.
2. Put your public ssh key in `~/.ssh/authorized_keys` there. Check: `ssh -o BatchMode=yes <user>@<host> "hc --version"`.
3. On your Mac: `hc machine add <name> <user>@<host>`, then `python3 -I factory/remote.py discover <name>`.
4. Add the floor the discovery lists, then run the checks in `demo/nodes-demo/README.md` against it
   (`scripts/test-remote.sh` and the others it lists).
5. Done when the floor shows in the panel with its machine and the checks pass. Undo: `hc machine rm <name>`.

EC2 only, and only after the human says yes (it spends money on their AWS account):

- Size and life: the smallest size that runs the demo (a `t3.small` class, 2 vCPU, 2 GiB), a 20 GiB disk, stopped
  and deleted the same day. Estimate, on-demand prices as last known (check the AWS pricing page, they change):
  about 0.02 USD an hour, so 8 hours is about 0.20 USD, plus the disk and a few cents of traffic. The ceiling is 1 USD.
- Security group: ssh (port 22) from your own address only, nothing else open.
- Tear down: terminate the instance and delete its disk and key pair when the checks end; confirm in the console that
  nothing is left running, since a forgotten instance is the only way this costs more.
