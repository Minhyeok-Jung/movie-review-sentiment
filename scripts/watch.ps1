# 재배포하는 동안 0.5초마다 리뷰 분석 API를 호출해서 성공/실패 횟수와 버전 변화를 기록한다.
# 사용법: powershell -ExecutionPolicy Bypass -File scripts\watch.ps1 -Seconds 600
param([int]$Seconds = 600, [string]$Base = "http://127.0.0.1:8000")

$end = (Get-Date).AddSeconds($Seconds)
$ok = 0; $fail = 0; $versions = @{}; $last = ""
$body = [Text.Encoding]::UTF8.GetBytes('{"text": "배우들 연기가 정말 최고였고 감동적인 영화"}')
$log = "watch_$(Get-Date -Format yyyyMMdd_HHmmss).csv"
"time,status,version,label,positive" | Out-File $log -Encoding utf8

while ((Get-Date) -lt $end) {
  $t = Get-Date -Format "HH:mm:ss.fff"
  try {
    $p = Invoke-RestMethod -Uri "$Base/api/predict" -Method Post -Body $body -ContentType "application/json; charset=utf-8" -TimeoutSec 2
    $h = Invoke-RestMethod -Uri "$Base/health" -TimeoutSec 2
    $ok++; $versions[$h.version]++
    if ($h.version -ne $last) { Write-Host "$t  version -> $($h.version)  ($($p.label) $($p.positive))"; $last = $h.version }
    "$t,ok,$($h.version),$($p.label),$($p.positive)" | Out-File $log -Append -Encoding utf8
  } catch {
    $fail++; Write-Host "$t  FAIL"
    "$t,fail,,," | Out-File $log -Append -Encoding utf8
  }
  Start-Sleep -Milliseconds 500
}

Write-Host ""
Write-Host "Total: $($ok + $fail)  OK: $ok  FAIL: $fail"
$versions.GetEnumerator() | ForEach-Object { Write-Host "  v$($_.Key): $($_.Value) responses" }
Write-Host "Log saved to $log"
