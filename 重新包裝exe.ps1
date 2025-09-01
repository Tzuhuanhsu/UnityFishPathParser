# Unity Fish Tool 重新包裝腳本
# PowerShell 版本

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "     重新包裝 Unity Fish Tool exe" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host

# 設定變數
$PythonExe = "C:/Python312/python.exe"
$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# 檢查 Python 是否存在
if (-not (Test-Path $PythonExe)) {
    Write-Host "❌ 錯誤：找不到 Python 執行檔 $PythonExe" -ForegroundColor Red
    Write-Host "請確認 Python 安裝路徑是否正確" -ForegroundColor Red
    Read-Host "按 Enter 結束"
    exit 1
}

# 切換到專案目錄
Set-Location $ProjectDir

# 清理舊的建置檔案
Write-Host "1. 清理舊的建置檔案..." -ForegroundColor Yellow
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }

Write-Host "2. 檢查必要檔案..." -ForegroundColor Yellow
$RequiredFiles = @("UnityJsonParser.py", "UnityFishTool.spec", "Config.ini", "魚種WaveData生成工具.xlsx")
foreach ($file in $RequiredFiles) {
    if (-not (Test-Path $file)) {
        Write-Host "❌ 缺少必要檔案：$file" -ForegroundColor Red
        Read-Host "按 Enter 結束"
        exit 1
    }
    Write-Host "✅ 找到：$file" -ForegroundColor Green
}

Write-Host
Write-Host "3. 開始重新包裝..." -ForegroundColor Yellow
Write-Host "執行命令：$PythonExe -m PyInstaller UnityFishTool.spec" -ForegroundColor Gray
Write-Host

try {
    & $PythonExe -m PyInstaller UnityFishTool.spec
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host
        Write-Host "✅ 包裝成功！" -ForegroundColor Green
        Write-Host
        Write-Host "產生的檔案：" -ForegroundColor Yellow
        Get-ChildItem "dist" | ForEach-Object { 
            Write-Host "  📄 $($_.Name) ($([math]::Round($_.Length/1MB, 2)) MB)" -ForegroundColor Cyan
        }
        
        Write-Host
        $choice = Read-Host "要測試 exe 檔案嗎？ (Y/N)"
        if ($choice -match "^[Yy]") {
            Write-Host
            Write-Host "測試執行 exe..." -ForegroundColor Yellow
            Set-Location "dist"
            .\UnityFishTool.exe
            Set-Location ".."
        }
    } else {
        Write-Host
        Write-Host "❌ 包裝失敗！錯誤代碼：$LASTEXITCODE" -ForegroundColor Red
    }
} catch {
    Write-Host
    Write-Host "❌ 執行過程中發生錯誤：$($_.Exception.Message)" -ForegroundColor Red
}

Write-Host
Read-Host "按 Enter 結束"
