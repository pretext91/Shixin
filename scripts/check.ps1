$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$oldPlatform = $env:QT_QPA_PLATFORM
$oldScale = $env:QT_SCALE_FACTOR
$oldFonts = $env:QT_QPA_FONTDIR
try {
    $python = '.\.venv\Scripts\python.exe'
    if (!(Test-Path -LiteralPath $python)) { throw 'Run setup.cmd and install requirements-dev.txt first.' }
    function Invoke-ShixinCheck {
        & $python -X utf8 @args
        if ($LASTEXITCODE -ne 0) { throw "Check failed: $args" }
    }
    $env:QT_QPA_PLATFORM = 'offscreen'
    $env:QT_QPA_FONTDIR = Join-Path $env:WINDIR 'Fonts'
    $env:QT_SCALE_FACTOR = '1'
    Invoke-ShixinCheck -m pip check
    Invoke-ShixinCheck -m ruff check desktop tests scripts
    Invoke-ShixinCheck -m ruff format --check desktop tests scripts
    foreach ($file in Get-ChildItem desktop,scripts -Filter '*.ps1') {
        $parseErrors = $null
        [void][System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$null, [ref]$parseErrors)
        if ($parseErrors.Count -gt 0) { throw $parseErrors[0] }
    }
    foreach ($suite in Get-ChildItem tests -Filter "test_*.py") {
        Invoke-ShixinCheck -X faulthandler -m unittest discover -s tests -p $suite.Name -v
    }
    foreach ($scale in '1.25','1.5','2') {
        $env:QT_SCALE_FACTOR = $scale
        Invoke-ShixinCheck -m unittest discover -s tests -p test_dropdown.py
    }
    if (Test-Path -LiteralPath .git) { Invoke-ShixinCheck scripts/check_index.py }
} finally {
    $env:QT_QPA_PLATFORM = $oldPlatform
    $env:QT_SCALE_FACTOR = $oldScale
    $env:QT_QPA_FONTDIR = $oldFonts
    Pop-Location
}
