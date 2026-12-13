$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = '.\tools\builder\Scripts\python.exe'
$build = Join-Path 'tools' ('portable-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $build | Out-Null
& $python -B -m PyInstaller --log-level WARN --windowed --onefile --noupx --icon "$PSScriptRoot\KareIz.ico" --name KareIz --specpath $build --workpath "$build\work" --distpath "$build\dist" panel.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller' }
Copy-Item LICENSE,README.md,TURKCE.md -Destination "$build\dist"
Get-FileHash "$build\dist\KareIz.exe"
