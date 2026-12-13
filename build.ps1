$ErrorActionPreference='Stop'
$python=if ($env:HANSU_PYTHON) {$env:HANSU_PYTHON} else {'.\.venv\Scripts\python.exe'}
& $python -m unittest
if ($LASTEXITCODE) {throw 'Tests failed'}
& $python -m PyInstaller --noconfirm --windowed --onedir --name Hansu --icon hansu.ico --add-data 'hansu.ico;.' --add-data 'digits.npz;.' --copy-metadata numpy --copy-metadata opencv-python-headless --copy-metadata pillow app.py
if ($LASTEXITCODE) {throw 'Build failed'}
Copy-Item README.md dist\Hansu
$base=& $python -c "import sys;print(sys.base_prefix)"
Copy-Item (Join-Path $base 'LICENSE.txt') dist\Hansu\Python-LICENSE.txt
$compiler=if ($env:ISCC) {$env:ISCC} else {'ISCC.exe'}
& $compiler /Qp setup.iss
if ($LASTEXITCODE) {throw 'Installer build failed'}
Get-FileHash dist\Hansu-Setup-x64.exe
