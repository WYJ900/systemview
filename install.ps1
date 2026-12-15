param([string]$SystemViewExe = $env:SV5_EXE)
$ErrorActionPreference = 'Stop'
if ($env:OS -ne 'Windows_NT') { throw 'Full integration requires Windows.' }
Get-Command git -ErrorAction Stop | Out-Null
$base = Join-Path $HOME '.local\share\systemview'
$venv = Join-Path $base 'venv'
$python = Join-Path $venv 'Scripts\python.exe'
$duoPython = Join-Path $HOME '.local\share\desktop-duo\venv\Scripts\python.exe'
$duo = Join-Path (Split-Path $PSScriptRoot) 'desktop-duo\scripts\duo.py'
if ((Test-Path -LiteralPath $duoPython) -and (Test-Path -LiteralPath $duo)) {
    $python = $duoPython
} else {
    Get-Command uv -ErrorAction Stop | Out-Null
    if (!(Test-Path -LiteralPath $python)) {
        if (Test-Path -LiteralPath $venv) { throw "Review incomplete environment at $venv" }
        uv venv --python 3.13 $venv
        if ($LASTEXITCODE) { throw 'Could not create the SystemView environment.' }
    }
    if (!(Test-Path -LiteralPath (Join-Path $venv 'pyvenv.cfg'))) { throw 'Expected a venv.' }
    uv pip install --python $python 'pillow==13.0.0' 'psutil==7.2.2' 'pywin32==312'
    if ($LASTEXITCODE) { throw 'Python dependency installation failed.' }
}
& $python -I -B -X utf8 -c "import PIL, psutil, win32gui, win32process"
if ($LASTEXITCODE) { throw "Check the Python environment at $python" }
& $python -I -B -X utf8 "$PSScriptRoot\scripts\provision.py"
if ($LASTEXITCODE) { throw 'Engine checks failed.' }
$tool = Join-Path $PSScriptRoot 'scripts\systemview.cmd'
& $tool check ami
if ($LASTEXITCODE) { throw 'Recipe check failed.' }
if ($SystemViewExe) {
    & $tool config (Resolve-Path -LiteralPath $SystemViewExe).Path
    if ($LASTEXITCODE) { throw 'Could not configure SystemView.' }
} elseif (!(Test-Path -LiteralPath (Join-Path $base 'state\config.json'))) {
    Write-Host 'Offline tools ready. For simulation rerun with -SystemViewExe <path to SysVu_32.exe>.'
    return
}
& $tool doctor
if ($LASTEXITCODE) { throw 'SystemView doctor failed.' }
