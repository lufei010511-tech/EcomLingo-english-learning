# 将本机后端 API (8000) 暴露到公网（需已安装 ngrok 并完成 ngrok config add-authtoken）
$ErrorActionPreference = "Stop"
$port = 8000
if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
    Write-Host "未找到 ngrok。请先安装，例如: winget install Ngrok.Ngrok" -ForegroundColor Yellow
    Write-Host "文档: docs/ngrok.md"
    exit 1
}
Write-Host "正在转发 http://127.0.0.1:$port -> ngrok (Ctrl+C 结束)" -ForegroundColor Cyan
ngrok http $port
