param(
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..").Path

if (-not $Python) {
    $ParentDir = Split-Path $Root -Parent
    $VenvPy = Join-Path $ParentDir "old\current\failure-identity-laundering\paper-stage\.venv\Scripts\python.exe"
    if (Test-Path -LiteralPath $VenvPy) {
        $Python = $VenvPy
    } else {
        $Python = (Get-Command python -ErrorAction Stop).Source
    }
}

# Remove Python bytecode caches before hashing
Get-ChildItem -LiteralPath $Root -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force

# Guard against hosting full IEEE manuscript PDF/LaTeX inside the public GitHub artifact
foreach ($ForbiddenManuscript in @("paper\latex", "paper\latex\saner2027.tex", "paper\latex\build-saner2027\saner2027.pdf")) {
    if (Test-Path -LiteralPath (Join-Path $Root $ForbiddenManuscript)) {
        throw "IEEE sharing guard: full manuscript path '$ForbiddenManuscript' must not be packaged in the public GitHub artifact."
    }
}

# Guard against accidental local-machine path leaks in tracked text files
$ForbiddenPaths = @(
    ("C:", "Users", "chuzh") -join "\",
    ("C:", "Users", "chuzh") -join "/",
    "Harness Engineering"
)
$TextExts = @(".md", ".txt", ".json", ".jsonl", ".csv", ".tex", ".bib", ".ps1", ".py", ".go", ".ts", ".js", ".mjs", ".patch", ".log", ".toml", ".lock")
foreach ($File in Get-ChildItem -LiteralPath $Root -Recurse -File) {
    if ($File.FullName -match '\\\.git\\') { continue }
    if ($TextExts -notcontains $File.Extension.ToLowerInvariant()) { continue }
    $Content = Get-Content -LiteralPath $File.FullName -Raw -ErrorAction SilentlyContinue
    foreach ($Marker in $ForbiddenPaths) {
        if ($Content -and $Content.IndexOf($Marker, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
            throw "Local path leak '$Marker' found in $($File.FullName)"
        }
    }
}

# Regenerate SANER2027-MANIFEST.sha256 over all release files
$ManifestPath = Join-Path $Root "SANER2027-MANIFEST.sha256"
$ManifestLines = foreach ($File in Get-ChildItem -LiteralPath $Root -Recurse -File | Sort-Object FullName) {
    if ($File.FullName -eq $ManifestPath) { continue }
    if ($File.FullName -match '\\\.git\\') { continue }
    $Relative = $File.FullName.Substring($Root.Length + 1).Replace('\', '/')
    "{0}  {1}" -f (Get-FileHash -Algorithm SHA256 -LiteralPath $File.FullName).Hash, $Relative
}
[IO.File]::WriteAllLines($ManifestPath, $ManifestLines, [Text.UTF8Encoding]::new($false))
Write-Output "Wrote manifest with $($ManifestLines.Count) entries."

# Run full artifact validation suite
Push-Location $Root
try {
    & (Join-Path $Root "artifact\saner2027\validate-core.ps1")
    if ($LASTEXITCODE -ne 0) { throw "validate-core.ps1 failed" }

    foreach ($Script in @(
        "scripts\validate_current_adjudication.py",
        "scripts\validate_focused_followup.py",
        "scripts\validate_go_counter_trace.py",
        "research-extension\agui-compatible-repair\validate.py",
        "research-extension\agui-compatible-repair\validate_input_domain.py",
        "scripts\audit_packaged_evidence.py",
        "scripts\test_focused_followup_guards.py",
        "scripts\test_systematic_log_guards.py"
    )) {
        Write-Output "=== Running $Script ==="
        & $Python -B $Script
        if ($LASTEXITCODE -ne 0) { throw "$Script failed with exit code $LASTEXITCODE" }
    }
    Write-Output "=== Running scripts\test_saner_artifact_guards.py ==="
    & $Python -B "scripts\test_saner_artifact_guards.py" $Root
    if ($LASTEXITCODE -ne 0) { throw "test_saner_artifact_guards.py failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

Write-Output "ALL RELEASE CHECKS PASSED."
