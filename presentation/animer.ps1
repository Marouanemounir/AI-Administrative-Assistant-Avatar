# Ajoute l'extrait vidéo, les transitions (Morphose) et les animations avec PowerPoint.
param([string]$Entree, [string]$Sortie, [string]$Images, [string]$Png)
$ErrorActionPreference = 'Stop'
$pp = New-Object -ComObject PowerPoint.Application
$dejaOuvert = $pp.Presentations.Count
$pres = $pp.Presentations.Open($Entree, 0, 0, 0)
try {
  $effets = @{ fondu = 10; balayage = 22; haut = 22; flotte = 39; zoom = 23 }
  foreach ($sl in $pres.Slides) {
    $tr = $sl.SlideShowTransition
    $tr.EntryEffect = $(if ($sl.SlideIndex -eq 1) { 1793 } else { 3954 })
    $tr.Duration = 1.1
    $tr.AdvanceOnClick = -1

    if ($sl.SlideIndex -eq 3) {
      $r = $sl.Shapes.Item('Place de la vidéo')
      $v = $sl.Shapes.AddMediaObject2((Join-Path $Images 'extrait.mp4'), 0, -1, $r.Left, $r.Top, $r.Width, $r.Height)
      $v.Name = 'Extrait de la démo'; $v.AlternativeText = "Extrait muet : l'avatar montre la date dépassée puis le timbre manquant"
      $v.MediaFormat.SetDisplayPictureFromFile((Join-Path $Images 'extrait.png'))
      $v.MediaFormat.Muted = -1
      $r.Delete()
      while ($sl.TimeLine.MainSequence.Count) { $sl.TimeLine.MainSequence.Item(1).Delete() }
      $e = $sl.TimeLine.MainSequence.AddEffect($v, 83, 0, 3)
    }

    $l = @()
    foreach ($sh in $sl.Shapes) { if ($sh.Name -match '^(.*)\|(\d+)\|(.)\|(\w+)$') { $l += [pscustomobject]@{ F = $sh; Nom = $matches[1]; Pas = [int]$matches[2]; Dec = $matches[3]; Effet = $matches[4]; Z = $sh.ZOrderPosition } } }
    $avant = -1
    foreach ($o in ($l | Sort-Object Pas, Z)) {
      # c = clic, a et e = après le précédent, s = avec un léger décalage, v = calé sur la vidéo
      $declenche = 2
      if ($o.Pas -ne $avant) { $declenche = $(if ($o.Dec -eq 'c') { 1 } else { 3 }); $rang = 0 }
      elseif ($o.Dec -eq 'e') { $declenche = 3 }
      $e = $sl.TimeLine.MainSequence.AddEffect($o.F, $effets[$o.Effet], 0, $declenche)
      if ($o.Effet -eq 'balayage') { $e.EffectParameters.Direction = 4 }
      if ($o.Effet -eq 'haut') { $e.EffectParameters.Direction = $(if ($o.Nom -like 'Images*') { 1 } else { 3 }) }
      $e.Timing.Duration = $(if ($o.Effet -eq 'haut') { 1.2 } else { 0.5 })
      if ($o.Dec -eq 's' -and $declenche -eq 2) { $rang++; $e.Timing.TriggerDelayTime = [Math]::Min($rang * 0.12, 1.2) }
      # Secondes de l'extrait où l'avatar montre la date, montre le timbre, puis termine
      if ($o.Dec -eq 'v') { $e.Timing.TriggerType = 2; $e.Timing.TriggerDelayTime = @(0, 4.6, 10.8, 13.2)[$o.Pas] }
      $e.Timing.SmoothEnd = -1
      $avant = $o.Pas
      $o.F.Name = $o.Nom
    }
    $clics = 0; foreach ($e in $sl.TimeLine.MainSequence) { if ($e.Timing.TriggerType -eq 1) { $clics++ } }
    "diapo $($sl.SlideIndex) : transition $($tr.EntryEffect), $($sl.TimeLine.MainSequence.Count) effets, $clics clics"
  }
  $pres.SaveAs($Sortie, 24)
  $pres.SaveCopyAs(($Sortie -replace '\.pptx$', '.pdf'), 32)
  if ($Png) { $pres.Export($Png, 'PNG', 1600, 900) }
} finally {
  $pres.Close()
  if ($dejaOuvert -eq 0) { $pp.Quit() }
}
