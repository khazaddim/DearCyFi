# Run the date-context repro in the custom DearCyGui environment.
# Example: .\run_date_context_repro.ps1 --headless --repair compare

$python = Join-Path $PSScriptRoot '.venv-dcg\Scripts\python.exe'
$repro = Join-Path $PSScriptRoot 'dearcyfi_date_context_repro.py'

if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
    Write-Error "Custom DearCyGui environment not found: $python. Create .venv-dcg and install the project and custom DearCyGui before running this script."
    exit 1
}

& $python $repro @args
exit $LASTEXITCODE
