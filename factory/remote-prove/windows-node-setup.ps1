# FA-078: set up a Windows machine as a remote node. NOT RUN YET: written for a later sitting with the machine reachable.
# Run in an ADMIN PowerShell on the Windows machine. Each step is separate and prints what it does; read it first.
# Usage: powershell -ExecutionPolicy Bypass -File windows-node-setup.ps1 [-WhatIf]
param([switch]$WhatIf)
$ErrorActionPreference = 'Stop'
function Do($label, [scriptblock]$cmd) { Write-Host "== $label"; if ($WhatIf) { Write-Host "   (skipped: -WhatIf)" } else { & $cmd } }

Do "OpenSSH server installed and running" {
  Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0 | Out-Null
  Set-Service -Name sshd -StartupType Automatic; Start-Service sshd
}
Do "Git for Windows (gives sh.exe, used as the ssh login shell below)" { winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements }
Do "Python 3 (the Store stub does not count)" { winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements }
Do "Node.js LTS (Claude Code needs it)" { winget install --id OpenJS.NodeJS.LTS -e --accept-source-agreements --accept-package-agreements }
Do "Claude Code" { npm install -g @anthropic-ai/claude-code }
Do "ssh login shell = Git's sh.exe (undo: Remove-ItemProperty -Path HKLM:\SOFTWARE\OpenSSH -Name DefaultShell)" {
  New-ItemProperty -Path HKLM:\SOFTWARE\OpenSSH -Name DefaultShell -Value "C:\Program Files\Git\usr\bin\sh.exe" -PropertyType String -Force | Out-Null
}
Do "work folder" { New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\work" | Out-Null }
Write-Host ""
Write-Host "Manual after this: put the Mac's public key in C:\ProgramData\ssh\administrators_authorized_keys (admin user) or %USERPROFILE%\.ssh\authorized_keys,"
Write-Host "run 'claude' once and /login, 'git clone' the floor's repository into the work folder. Then on the Mac: sh factory/remote-prove/prove-machine.sh <machine> <floor>"
