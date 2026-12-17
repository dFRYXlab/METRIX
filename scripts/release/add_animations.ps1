$ErrorActionPreference = "Stop"
$root = "G:\michack3-portable\release\Presentation-v2.0"
$pptx = Join-Path $root "METRIX_Presentation.pptx"
$pdf  = Join-Path $root "METRIX_Presentation.pdf"
$plan = Get-Content (Join-Path $root "animation-plan.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$pp = New-Object -ComObject PowerPoint.Application
$pp.Visible = -1
$pres = $pp.Presentations.Open($pptx, $false, $false, $true)
$results = @()
try {
    for ($i = 1; $i -le $pres.Slides.Count; $i++) {
        $s = $pres.Slides.Item($i)
        $key = [string]$i
        $entries = $plan.animations.$key
        $before = $s.TimeLine.MainSequence.Count
        foreach ($entry in $entries) {
            $sh = $s.Shapes.Item($entry.name)
            $eff = [int]$entry.effect
            $trig = [int]$entry.trigger
            [void]$s.TimeLine.MainSequence.AddEffect($sh, $eff, 0, $trig)
        }
        # Restrained native fade transition between slides; advance on click only, no automatic timing.
        $s.SlideShowTransition.EntryEffect = 3849
        $s.SlideShowTransition.AdvanceOnClick = -1
        $s.SlideShowTransition.AdvanceOnTime = 0
        $effects = @()
        foreach ($e in $s.TimeLine.MainSequence) {
            $effects += [ordered]@{ shape = $e.Shape.Name; effect_type = [int]$e.EffectType; trigger_type = [int]$e.Timing.TriggerType; duration_s = [double]$e.Timing.Duration }
        }
        $results += [ordered]@{ slide = $i; shapes_total = $s.Shapes.Count; sequence_before = $before; sequence_after = $s.TimeLine.MainSequence.Count; transition_entry_effect = [int]$s.SlideShowTransition.EntryEffect; advance_on_click = [int]$s.SlideShowTransition.AdvanceOnClick; effects = $effects }
    }
    $pres.Save()
    if (Test-Path -LiteralPath $pdf) { Remove-Item -LiteralPath $pdf -Force }
    $pres.SaveAs($pdf, 32)
    $meta = [ordered]@{
        application = "Microsoft PowerPoint COM"; version = $pp.Version; pptx = $pptx; pdf = $pdf
        slides = $pres.Slides.Count; slide_width_pt = $pres.PageSetup.SlideWidth; slide_height_pt = $pres.PageSetup.SlideHeight
        native_animation_effects_total = ($results | ForEach-Object { $_.sequence_after } | Measure-Object -Sum).Sum
        per_slide = $results
    }
} finally {
    if ($pres) { $pres.Close() }
    if ($pp) { $pp.Quit(); [System.Runtime.InteropServices.Marshal]::ReleaseComObject($pp) | Out-Null }
}
$ver = Join-Path $root "verification"; New-Item -ItemType Directory -Force -Path $ver | Out-Null
$meta | ConvertTo-Json -Depth 8 | Set-Content (Join-Path $ver "com-animation-verification.json") -Encoding UTF8
Write-Output ("slides=" + $meta.slides + " total_native_effects=" + $meta.native_animation_effects_total + " size=" + $meta.slide_width_pt + "x" + $meta.slide_height_pt)
foreach ($r in $results) { Write-Output ("slide " + $r.slide + " shapes=" + $r.shapes_total + " effects=" + $r.sequence_after + " transition=" + $r.transition_entry_effect) }
