@echo off
echo ========================================
echo   横山沛郡族谱启动脚本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

echo [1/3] 检查依赖...
pip show flask >nul 2>&1
if %errorlevel% neq 0 (
    echo [提示] 正在安装依赖...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
) else (
    echo [✓] 依赖已安装
)

echo.
echo [2/3] 检查环境变量...
if not exist .env (
    echo [警告] .env 文件不存在，将使用默认配置
) else (
    echo [✓] .env 文件存在
)

echo.
echo [3/3] 启动应用...
echo.
echo ========================================
echo   应用将在 http://127.0.0.1:5000 启动
echo   按 Ctrl+C 停止应用
echo ========================================
echo.

python app.py

pause
