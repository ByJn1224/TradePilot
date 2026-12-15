# 9번 장: 왼쪽 기존 서비스 상자 폭 줄이기 + 클릭하면 세 상자가 TradePilot 상자로 빨려 들어가는 애니메이션
# 사용: powershell -File anim_09.ps1 -src 원본.pptx -out 결과.pptx   (그 뒤 export_embed.ps1 로 글꼴 넣어 다시 저장)
param([string]$src, [string]$out, [int]$newW = 2900000, [double]$DUR = 0.7)   # DUR: 상자 하나가 빨려 들어가는 시간(초)
$ErrorActionPreference = "Stop"
$E = 12700.0   # EMU → pt
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($src, 0, 0, 0)
try {
$s = $p.Slides(9)
$PW = [double]$p.PageSetup.SlideWidth; $PH = [double]$p.PageSetup.SlideHeight   # ($sh 와 이름이 겹치지 않게)

$x0 = 609600 / $E; $oldW = 3500000 / $E; $d = $oldW - $newW / $E
# 1) 왼쪽 열(제목 '기존 서비스' 포함) 넓은 도형만 폭 줄이기
foreach ($sh in @($s.Shapes)) {
  if ($sh.Left -lt ($x0 + $oldW - 5) -and $sh.Top -gt (1400000 / $E) -and $sh.Width -gt (1000000 / $E)) { $sh.Width = $sh.Width - $d }
}
# 2) 상자마다 안에 든 도형을 묶기
$cards = @($s.Shapes | Where-Object { $_.Left -lt ($x0 + 5) -and $_.Height -gt (1000000 / $E) -and $_.Top -gt (1700000 / $E) -and $_.Width -lt ($oldW - 1) } | Sort-Object Top)
$groups = New-Object System.Collections.ArrayList
foreach ($c in $cards) {
  $names = @($s.Shapes | Where-Object { $_.Left -ge $c.Left - 1 -and ($_.Left + $_.Width) -le ($c.Left + $c.Width + 1) -and $_.Top -ge $c.Top - 1 -and ($_.Top + $_.Height) -le ($c.Top + $c.Height + 1) } | ForEach-Object { $_.Name })
  $g = $s.Shapes.Range([object[]]$names).Group()
  $g.Name = "기존서비스_" + ($groups.Count + 1)
  [void]$groups.Add($g)
}
# TradePilot 진한 상자 + 글자 묶기
$tp = @($s.Shapes | Where-Object { $_.Height -gt (3000000 / $E) -and $_.Left -gt (4000000 / $E) -and $_.Left -lt (5000000 / $E) })[0]
$tpn = @($s.Shapes | Where-Object { $_.Left -ge $tp.Left - 1 -and ($_.Left + $_.Width) -le ($tp.Left + $tp.Width + 1) -and $_.Top -ge $tp.Top - 1 -and ($_.Top + $_.Height) -le ($tp.Top + $tp.Height + 1) } | ForEach-Object { $_.Name })
$tpg = $s.Shapes.Range([object[]]$tpn).Group(); $tpg.Name = "TradePilot_상자"
$tx = [double]$tpg.Left + [double]$tpg.Width / 2; $ty = [double]$tpg.Top + [double]$tpg.Height / 2

# 3) 애니메이션: 클릭 한 번 → 세 상자가 차례로(0.15초 간격) 0.7초 동안 TradePilot 가운데로 날아가며 작아지고 사라짐 → TradePilot 상자가 한 번 살짝 커졌다 돌아옴
$seq = $s.TimeLine.MainSequence
for ($i = 0; $i -lt $groups.Count; $i++) {
  $g = $groups[$i]
  $trig = if ($i -eq 0) { 1 } else { 2 }          # 1: 클릭할 때, 2: 이전과 함께
  $m = $seq.AddEffect($g, 127, 0, $trig)             # 이동 경로 효과(127)를 받아 경로만 바꿈 (사용자 지정 0 은 '나타내기'로 잡혀 처음부터 숨겨짐)
  $m.Timing.Duration = $DUR; $m.Timing.TriggerDelayTime = 0.15 * $i
  $m.Timing.Accelerate = 0.6
  $gl = [double]$g.Left; $gw = [double]$g.Width; $gt = [double]$g.Top; $gh = [double]$g.Height
  $dx = ($tx - ($gl + $gw / 2)) / $PW; $dy = ($ty - ($gt + $gh / 2)) / $PH
  $mv = $m.Behaviors.Item(1); $mv.MotionEffect.Path = ("M 0 0 L {0} {1} E" -f $dx.ToString([Globalization.CultureInfo]::InvariantCulture), $dy.ToString([Globalization.CultureInfo]::InvariantCulture))
  $sc = $m.Behaviors.Add(3)   # 3: 크기
  $sc.ScaleEffect.ToX = 8; $sc.ScaleEffect.ToY = 8
  $f = $seq.AddEffect($g, 10, 0, 2); $f.Exit = -1  # 사라지기(페이드)
  $f.Timing.Duration = 0.25; $f.Timing.TriggerDelayTime = 0.15 * $i + $DUR - 0.25
}
$pulse = $seq.AddEffect($tpg, 59, 0, 2)              # 강조: 커졌다 작아지기
$pulse.Timing.TriggerDelayTime = 0.15 * ($groups.Count - 1) + $DUR; $pulse.Timing.Duration = 0.5
$pulse.Timing.AutoReverse = -1
$pulse.Behaviors(1).ScaleEffect.ByX = 108; $pulse.Behaviors(1).ScaleEffect.ByY = 108

"효과 수: " + $seq.Count
$p.SaveAs($out, 24)
} finally { $p.Close(); $pp.Quit() }
