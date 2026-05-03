# 将本机前端 (5173) 暴露到公网；/api 由 Vite 代理到后端（需已安装 ngrok 并完成 add-authtoken）
$ErrorActionPreference = "Stop"
$port = 5173
if (-not (Get-Command ngrok -ErrorAction SilentlyContinue)) {
    Write-Host "未找到 ngrok。请先安装，例如: winget install Ngrok.Ngrok" -ForegroundColor Yellow
    Write-Host "文档: docs/ngrok.md"
    exit 1
}
Write-Host "正在转发 http://127.0.0.1:$port -> ngrok (Ctrl+C 结束)" -ForegroundColor Cyan
Write-Host "请确保 Vite/前端容器已在 $port 监听。" -ForegroundColor DarkGray
ngrok http $port
