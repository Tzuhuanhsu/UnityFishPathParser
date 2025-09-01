@echo off
echo ========================================
echo     重新包裝 Unity Fish Tool exe
echo ========================================
echo.

:: 設定 Python 執行檔路徑
set PYTHON_EXE=C:/Python312/python.exe

:: 檢查 Python 是否存在
if not exist "%PYTHON_EXE%" (
    echo 錯誤：找不到 Python 執行檔 %PYTHON_EXE%
    echo 請確認 Python 安裝路徑是否正確
    pause
    exit /b 1
)

:: 切換到腳本所在目錄
cd /d "%~dp0"

echo 1. 清理舊的建置檔案...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

echo.
echo 2. 開始重新包裝...
echo 執行命令: %PYTHON_EXE% -m PyInstaller UnityFishTool.spec
echo.

%PYTHON_EXE% -m PyInstaller UnityFishTool.spec

if %ERRORLEVEL% == 0 (
    echo.
    echo ✅ 包裝成功！
    echo.
    echo 產生的檔案位置：
    dir dist /b
    echo.
    echo 要測試 exe 檔案嗎？ (Y/N)
    set /p choice=
    if /i "%choice%"=="Y" (
        echo.
        echo 測試執行 exe...
        cd dist
        UnityFishTool.exe
        cd ..
    )
) else (
    echo.
    echo ❌ 包裝失敗！錯誤代碼：%ERRORLEVEL%
    echo 請檢查錯誤訊息
)

echo.
echo 按任意鍵結束...
pause >nul
