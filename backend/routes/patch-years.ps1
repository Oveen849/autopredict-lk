# Fixes the year gaps. Run from the project root folder (autopredict-lk).

if (-not (Test-Path 'ml\src\predict.py')) {
  Write-Host 'Run this script from the project root folder (the one containing ml, backend and frontend).' -ForegroundColor Red
  exit 1
}

function Patch-File($path, $edits) {
  $full = Join-Path (Get-Location) $path
  if (-not (Test-Path $full)) {
    Write-Host "FILE NOT FOUND: $path" -ForegroundColor Red
    return
  }
  $text = [System.IO.File]::ReadAllText($full).Replace("`r`n", "`n")
  foreach ($edit in $edits) {
    $old = $edit.Old.Replace("`r`n", "`n")
    $new = $edit.New.Replace("`r`n", "`n")
    if (-not $text.Contains($old)) {
      Write-Host "NOT FOUND in $path : $($edit.Name). Nothing was changed in this file." -ForegroundColor Red
      return
    }
    $text = $text.Replace($old, $new)
  }
  [System.IO.File]::WriteAllText($full, $text, (New-Object System.Text.UTF8Encoding $false))
  Write-Host "Patched $path" -ForegroundColor Green
}

# ---------------------------------------------------------------- predict.py
$helperOld = 'def year_support(year_counts, year, tolerance):'
$helperNew = @'
def _format_years(years):
    """[2012, 2013, 2014, 2016] -> '2012-2014, 2016'"""
    if not years:
        return "none"
    years = sorted(years)
    parts, start, previous = [], years[0], years[0]
    for year in years[1:]:
        if year == previous + 1:
            previous = year
            continue
        parts.append(str(start) if start == previous else f"{start}-{previous}")
        start = previous = year
    parts.append(str(start) if start == previous else f"{start}-{previous}")
    return ", ".join(parts)


def year_support(year_counts, year, tolerance):
'@

$methodOld = 'def models_for(self, brand):'
$methodNew = @'
def supported_years(self, family):
        """Years that pass the year check for this vehicle (family = its catalog entry)."""
        rules = self.rules
        return [
            year
            for year in range(family["year_min"], family["year_max"] + 1)
            if year_support(family["year_counts"], year, rules["year_tolerance_years"])
            >= rules["min_support"]
        ]

    def models_for(self, brand):
'@

Patch-File 'ml\src\predict.py' @(
  @{ Name = 'year helper';   Old = $helperOld; New = $helperNew },
  @{ Name = 'supported_years method'; Old = $methodOld; New = $methodNew },
  @{ Name = 'error message';
     Old = 'f"Supported years: {family[''year_min'']} to {family[''year_max'']}."';
     New = 'f"Supported years: {_format_years(self.supported_years(family))}."' }
)

# -------------------------------------------------------------------- api.py
Patch-File 'backend\routes\api.py' @(
  @{ Name = 'supported_years in the models list';
     Old = '"year_max": info["year_max"],';
     New = "`"year_max`": info[`"year_max`"],`n            `"supported_years`": predictor.supported_years(info)," }
)

# ---------------------------------------------------------------- Predict.jsx
Patch-File 'frontend\src\pages\Predict.jsx' @(
  @{ Name = 'year dropdown filter';
     Old = ').map((year) => ({ value: String(year), label: String(year) }))';
     New = ")`n        .filter((year) => selectedModel.supported_years.includes(year))`n        .map((year) => ({ value: String(year), label: String(year) }))" }
)

# ------------------------------------------------- make_test_predictions.py
Patch-File 'backend\tools\make_test_predictions.py' @(
  @{ Name = 'docstring backslash';
     Old = 'python tools\make_test_predictions.py 80';
     New = 'python tools/make_test_predictions.py 80' },
  @{ Name = 'pick an accepted year';
     Old = '"year": random.randint(item["year_min"], item["year_max"]),';
     New = '"year": random.choice(item["supported_years"]),' }
)

Write-Host ''
Write-Host 'Done. Now stop and restart the Flask server (Ctrl+C, then python app.py).' -ForegroundColor Green