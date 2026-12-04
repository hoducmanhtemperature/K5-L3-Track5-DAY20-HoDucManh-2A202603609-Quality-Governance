$Python = Join-Path $PSScriptRoot ".venv/Scripts/python.exe"
if (-not (Test-Path $Python)) { $Python = "python" }
& $Python (Join-Path $PSScriptRoot "run.py") @args
exit $LASTEXITCODE
