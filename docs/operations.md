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

## Prove a second machine and an EC2 instance as remote floors (FA-078)
Written, not run: the second machine is a Windows box that is not reachable yet, and nothing has been created on AWS. Scripts are in `factory/remote-prove/`; refine the steps when the machine is reachable.

### Second machine (Windows)
1. On the machine, in an admin PowerShell, read then run `factory/remote-prove/windows-node-setup.ps1` (`-WhatIf` prints the steps only). It installs OpenSSH server, Git, Python 3, Node and Claude Code, sets Git's `sh.exe` as the ssh login shell (the `hc_missing` workaround above, with its undo) and makes `%USERPROFILE%\work`.
2. By hand: put the Mac's public key in the machine's `authorized_keys` (admin users: `C:\ProgramData\ssh\administrators_authorized_keys`), run `claude` once and `/login`, `git clone` the floor's repository into the work folder.
3. On the Mac: `hc machine add --name <machine> --install --via "ssh -i ~/.ssh/<key> <user>@<host>"`, then `hc machine ls --json` must say `connected`.
4. `python3 -I factory/remote.py add <machine> <floor> <checkout>`, then `sh factory/remote-prove/prove-machine.sh <machine> <floor>`: it lists, reads and prints only (machine connected, `discover`, `state`, `ready`, `consolidate check`).
5. Known gaps for Windows are in `docs/windows-node.md` (guard and hooks cannot run there, so the floor stays read-only: `ready` will say agents cannot start).

### EC2 instance
Needs the `aws` CLI logged in to an account you own; the human decides to spend.
1. `sh factory/remote-prove/ec2-node.sh plan` prints what would be made and the cost; it calls nothing.
2. `... create --yes` makes a key pair, a security group (ssh from your current IP only) and one `t3.small` Ubuntu 24.04 instance, and prints the ssh line. About 0.03 USD an hour all in (instance, 16 GB disk, public IPv4): a four hour demo is about 0.10 USD, a month left running about 20 USD. Prices change; check AWS's page.
3. `... setup ubuntu@<ip>` installs git, python3, node and Claude Code. Then `claude` and `/login` on it, and clone the floor into `~/work`.
4. Add the machine (step 3 above, with the key `~/.ssh/herdr-ec2`) and run `prove-machine.sh`.
5. `... destroy --yes` terminates the instance and removes the group and key pair. Always run it when done, then check `aws ec2 describe-instances` shows nothing tagged `herdr-node-demo`.
