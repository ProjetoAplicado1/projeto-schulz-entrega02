@echo off
echo ========================================================
echo   Gerando Executavel SAECQ - Schulz S.A. (.exe)
echo ========================================================
python -m PyInstaller --noconfirm --onefile --windowed --name "Schulz_Calibracao" 07_gerador_certificado.py
echo.
echo Build finalizado! O executavel esta na pasta dist\Schulz_Calibracao.exe
pause