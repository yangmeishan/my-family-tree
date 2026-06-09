# 测试族谱API
# 1. 先登录获取Session
$loginResponse = Invoke-WebRequest -Uri "http://127.0.0.1:5000/login" -Method POST -Body @{username="admin"; password="admin123"} -SessionVariable familySession

# 2. 然后访问API
try {
    $apiResponse = Invoke-WebRequest -Uri "http://127.0.0.1:5000/api/tree/1" -WebSession $familySession
    Write-Host "API状态: $($apiResponse.StatusCode)"
    Write-Host "内容类型: $($apiResponse.Headers['Content-Type'])"
    Write-Host "响应内容: $($apiResponse.Content.Substring(0, [Math]::Min(500, $apiResponse.Content.Length)))"
} catch {
    Write-Host "错误: $_"
    if ($_.Exception.Response) {
        $stream = $_.Exception.Response.GetResponseStream()
        $reader = New-Object System.IO.StreamReader($stream)
        $responseBody = $reader.ReadToEnd()
        Write-Host "响应内容: $responseBody"
    }
}
