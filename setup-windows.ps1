# Started by START-SETUP.bat. Never contacts or moves the robot.
param([string]$ConfigPath = (Join-Path $env:USERPROFILE '.wslconfig'), [switch]$ConfigOnly)
$env:WSL_UTF8 = '1'

function Get-Ubuntu {
    $names = @(wsl.exe -l -q 2>$null | ForEach-Object { ($_ -replace "`0", '').Trim() })
    $names | Where-Object { $_ -like 'Ubuntu*' } | Select-Object -First 1
}

# Returns $true if the file was changed.
function Set-Mirrored([string]$path) {
    $lines = @()
    if (Test-Path -LiteralPath $path) { $lines = @(Get-Content -LiteralPath $path) }
    $out = New-Object System.Collections.Generic.List[string]
    $inWsl2 = $false; $done = $false
    foreach ($line in $lines) {
        if ($line -match '^\s*\[(.+?)\]') {
            $inWsl2 = ($Matches[1].Trim() -eq 'wsl2')
            $out.Add($line)
            if ($inWsl2 -and -not $done) { $out.Add('networkingMode=mirrored'); $done = $true }
            continue
        }
        if ($inWsl2 -and $line -match '^\s*networkingMode\s*=') { continue }
        $out.Add($line)
    }
    if (-not $done) { $out.Add('[wsl2]'); $out.Add('networkingMode=mirrored') }
    if (($out -join "`n") -eq ($lines -join "`n")) { return $false }
    if (Test-Path -LiteralPath $path) {
        Copy-Item -LiteralPath $path -Destination "$path.backup-$(Get-Date -Format yyyyMMdd-HHmmss)" -ErrorAction Stop
    }
    [System.IO.File]::WriteAllLines($path, $out)
    return $true
}

if ($ConfigOnly) { Set-Mirrored $ConfigPath; exit 0 }

Write-Host "`n[1/3] Looking for Ubuntu in WSL..."
$distro = Get-Ubuntu
if (-not $distro) {
    Write-Host 'Ubuntu is not installed. Installing it now (large download).'
    Write-Host 'Choose a username and password when asked. If you then see an Ubuntu prompt, type: exit'
    wsl.exe --install -d Ubuntu
    $distro = Get-Ubuntu
    if (-not $distro) {
        Write-Host "`n[STOP] Ubuntu is not ready yet. Restart Windows, then double-click START-SETUP.bat again."
        exit 1
    }
}
Write-Host "Using $distro"

Write-Host "`n[2/3] Setting up the project in $distro (it may ask for your Ubuntu password)..."
wsl.exe -d $distro --cd "$PSScriptRoot" --exec bash ./install-in-ubuntu.sh
if ($LASTEXITCODE -ne 0) { Write-Host "`n[STOP] Project setup failed. The reason is shown above."; exit 1 }

Write-Host "`n[3/3] Letting WSL reach the robot's network..."
$build = [Environment]::OSVersion.Version.Build
if ($build -lt 22621) {
    # Windows 10: WSL reaches the robot through Windows' own Ethernet connection.
    Write-Host "Windows build ${build}: no WSL network change needed."
} else {
    if (Set-Mirrored $ConfigPath) {
        Write-Host "Updated $ConfigPath (any previous version was backed up beside it)."
    } else { Write-Host 'Already configured.' }
    Write-Host 'WSL must restart to use this. That also stops Docker containers and other open WSL windows.'
    if ((Read-Host 'Restart WSL now? Type Y or N') -match '^[Yy]') {
        wsl.exe --shutdown
        Write-Host 'WSL stopped. It starts again when you next open Ubuntu.'
    } else { Write-Host 'Skipped. Later, run: wsl --shutdown' }
}

Write-Host "`nPC SETUP FINISHED. Still to do: set the Ethernet address in Windows and connect the robot."
Write-Host "Then in PowerShell:  wsl -d $distro --cd ~"
Write-Host 'And in Ubuntu:       cd ~/tal-brabo-ready && bash check.sh'
