@echo off
echo ========================================
echo    Unity Fish Tool - Excel to JSON
echo ========================================
echo.

cd /d "%~dp0"

echo 正在處理 Excel 檔案...
.\UnityFishTool.exe

echo.
echo 處理完成！產生的檔案位於 res 目錄：
if exist "res" (
    dir res\*.json /b
) else (
    echo 未找到 res 目錄
)

echo.
echo 按任意鍵結束...
pause >nul
