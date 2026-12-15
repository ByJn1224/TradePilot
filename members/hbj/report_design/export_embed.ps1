param($src,$out,$pdf,$embedded,$ttf)  # ttf: pretendard_otf2ttf.py 로 만든 TTF 폴더
$sig = '[DllImport("gdi32.dll", CharSet=CharSet.Unicode)] public static extern int AddFontResourceW(string f);'
Add-Type -MemberDefinition $sig -Name G -Namespace W
Get-ChildItem $ttf -Filter '*.ttf' | ForEach-Object { "$($_.Name) " + [W.G]::AddFontResourceW($_.FullName) }
New-Item -ItemType Directory -Force $out | Out-Null
$pp = New-Object -ComObject PowerPoint.Application
$p = $pp.Presentations.Open($src, $true, $false, $false)
$i=1; foreach($s in $p.Slides){ $s.Export("$out\s$('{0:D2}' -f $i).png","PNG",1280,720); $i++ }
$p.SaveAs($pdf, 32)
$p.SaveAs($embedded, 24, -1)   # pptx + 글꼴 포함
$p.Close(); $pp.Quit()
