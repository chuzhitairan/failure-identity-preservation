$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$ManifestMembers = @{}

$Manifest = Join-Path $Root "SANER2027-MANIFEST.sha256"
if (-not (Test-Path -LiteralPath $Manifest)) {
    throw "Missing package manifest: $Manifest"
}

foreach ($Line in Get-Content -LiteralPath $Manifest) {
    if (-not $Line.Trim()) { continue }
    $Parts = $Line -split "  ", 2
    if ($Parts.Count -ne 2) { throw "Malformed manifest line: $Line" }
    $Expected = $Parts[0].Trim().ToUpperInvariant()
    $Relative = $Parts[1].Trim().Replace('/', [IO.Path]::DirectorySeparatorChar)
    $ManifestMembers[$Relative.Replace('\', '/')] = $true
    $Path = Join-Path $Root $Relative
    if (-not (Test-Path -LiteralPath $Path)) { throw "Missing file: $Relative" }
    $Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash.ToUpperInvariant()
    if ($Actual -ne $Expected) { throw "Hash mismatch: $Relative" }
}

function Resolve-EvidenceFile([string]$Reference) {
    $Path = [IO.Path]::GetFullPath((Join-Path $Root $Reference))
    if (-not $Path.StartsWith($Root + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Evidence reference escapes artifact root: $Reference"
    }
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Missing transitive evidence: $Reference"
    }
    if (-not $ManifestMembers.ContainsKey($Reference.Replace('\', '/'))) {
        throw "Evidence absent from manifest: $Reference"
    }
    return $Path
}

$Boundaries = Import-Csv (Join-Path $Root "data\current\boundaries-final.csv")
if ($Boundaries.Count -ne 39) { throw "Expected 39 retained records; found $($Boundaries.Count)" }
$Affected = @($Boundaries | Where-Object { $_.result_level -eq "STRICT_LAUNDERING" })
$Legal = @($Boundaries | Where-Object { $_.result_level -eq "LEGAL" })
if ($Affected.Count -ne 8 -or $Legal.Count -ne 31) {
    throw "Expected 8 affected and 31 historical comparison labels; found $($Affected.Count)/$($Legal.Count)"
}

$Clusters = Import-Csv (Join-Path $Root "data\current\clusters-final.csv")
$AffectedClusters = @($Clusters | Where-Object { $_.result_level -eq "STRICT_LAUNDERING" })
$ImplementationClusters = @($AffectedClusters.mechanism_cluster | Sort-Object -Unique)
if ($ImplementationClusters.Count -ne 4) {
    throw "Expected four original affected implementation clusters"
}

$Systematic = Get-Content -LiteralPath (Join-Path $Root "artifact\systematic-validation\RESULTS.json") -Raw | ConvertFrom-Json
if ($Systematic.maf_go.intervention_changes_consumer_outcome -ne 39) {
    throw "MAF Go changed-outcome count drifted"
}
if ($Systematic.native_condition_executions -ne 216) {
    throw "Generated native execution count drifted"
}

$ConformingCoverage = Get-Content -LiteralPath (Join-Path $Root "artifact\protocol\CONFORMING-EVIDENCE-COVERAGE.json") -Raw | ConvertFrom-Json
if ($ConformingCoverage.status -ne "PASS" -or
    $ConformingCoverage.study_evidence.records_with_clean_receipts -ne 31 -or
    $ConformingCoverage.study_evidence.execution_scope.DOWNSTREAM_EXECUTED -ne 8 -or
    $ConformingCoverage.study_evidence.execution_scope.PARTIAL_DOWNSTREAM -ne 4 -or
    $ConformingCoverage.study_evidence.execution_scope.TARGET_ONLY -ne 17 -or
    $ConformingCoverage.study_evidence.execution_scope.UNCONFIRMED -ne 2 -or
    $ConformingCoverage.native_test_scope.registered_or_nearby_consumer -ne 12 -or
    $ConformingCoverage.native_test_scope.target_or_carrier_only -ne 13 -or
    $ConformingCoverage.native_test_scope.alternate_path -ne 5 -or
    $ConformingCoverage.native_test_scope.none -ne 1) {
    throw "Conforming-path evidence coverage drifted"
}

# Summaries alone are insufficient: resolve and hash every retained path's
# original clean-run receipts, including pipe-separated paired conditions.
$Registry = @(Import-Csv (Join-Path $Root "artifact\current-reproduction-registry.csv"))
$ReceiptFiles = @{}
foreach ($Boundary in $Boundaries) {
    $Rows = @($Registry | Where-Object { $_.path_id -eq $Boundary.path_id })
    if ($Rows.Count -ne 1) { throw "Expected one registry entry for $($Boundary.path_id)" }
    $Row = $Rows[0]
    if ($Row.formal_clean_status -ne "CLEAN_RERUN_01_PASS" -or -not $Row.formal_clean_locator) {
        throw "Missing clean-run evidence for $($Boundary.path_id)"
    }
    $Material = @()
    $References = @($Row.formal_clean_locator -split '\|')
    foreach ($Reference in $References) {
        $Path = Resolve-EvidenceFile $Reference
        $Hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash
        $Material += "$(Split-Path $Path -Leaf):$Hash"
        $ReceiptFiles[$Reference] = $true
    }
    if ($References.Count -eq 1 -and $Row.formal_clean_locator -notmatch '/reuse-cells/') {
        $Actual = $Hash
    } else {
        $Hasher = [Security.Cryptography.SHA256]::Create()
        try {
            $Bytes = $Hasher.ComputeHash([Text.Encoding]::UTF8.GetBytes(($Material -join "`n")))
            $Actual = [BitConverter]::ToString($Bytes).Replace('-', '')
        } finally { $Hasher.Dispose() }
    }
    if ($Actual -ne $Row.formal_clean_receipt_sha256) {
        throw "Registry receipt hash mismatch for $($Boundary.path_id)"
    }
}
$CoverageIds = @($ConformingCoverage.paths.path_id)
if ($CoverageIds.Count -ne 31 -or @($CoverageIds | Sort-Object -Unique).Count -ne 31 -or
    @(Compare-Object $Legal.path_id $CoverageIds).Count -ne 0) {
    throw "Conforming coverage path membership differs from final census"
}
foreach ($Coverage in $ConformingCoverage.paths) {
    $Row = $Registry | Where-Object { $_.path_id -eq $Coverage.path_id }
    if ($Coverage.clean_receipt -ne $Row.formal_clean_locator) {
        throw "Conforming receipt link differs from registry for $($Coverage.path_id)"
    }
}
$ScopeAudit = @(Import-Csv (Resolve-EvidenceFile "data/current/consumer-execution-audit.csv"))
if ($ScopeAudit.Count -ne 31 -or @(Compare-Object $Legal.path_id $ScopeAudit.path_id).Count -ne 0) {
    throw "Execution-scope audit membership drifted"
}
foreach ($Scope in $ScopeAudit) {
    $Coverage = $ConformingCoverage.paths | Where-Object { $_.path_id -eq $Scope.path_id }
    if ($Coverage.execution_scope -ne $Scope.execution_scope -or $Coverage.probe -ne $Scope.probe -or
        $Coverage.evidence_limit -ne $Scope.evidence_limit) { throw "Execution-scope record drifted: $($Scope.path_id)" }
    $null = Resolve-EvidenceFile $Scope.probe
}
foreach ($Group in $ScopeAudit | Group-Object execution_scope) {
    if ($ConformingCoverage.study_evidence.execution_scope.($Group.Name) -ne $Group.Count) {
        throw "Execution-scope count drifted: $($Group.Name)"
    }
}
# Explicit local import closure of the two census runners. Third-party locks
# are checked below; this does not attest to installation or native execution.
foreach ($Dependency in @("runners/maf_runner.py", "runners/langchain_runner.py", "observer_contract.py")) {
    $null = Resolve-EvidenceFile "artifact/probes/tool-error-observer-gate/$Dependency"
}
$ProbePlan = Import-Csv (Join-Path $Root "artifact/probe-execution-plan.csv")
foreach ($Probe in $ProbePlan) {
    if ($Probe.runner.StartsWith("artifact/")) { $null = Resolve-EvidenceFile $Probe.runner }
}
foreach ($Environment in Get-ChildItem (Join-Path $Root "artifact/environments") -Directory) {
    foreach ($Name in @("pyproject.toml", "uv.lock")) {
        $null = Resolve-EvidenceFile "artifact/environments/$($Environment.Name)/$Name"
    }
}
$SecondRun = Get-Content (Join-Path $Root "artifact/runs/clean-reproduction-02/summary.json") -Raw | ConvertFrom-Json
foreach ($Receipt in $SecondRun.receipts) {
    $Path = Resolve-EvidenceFile "artifact/runs/clean-reproduction-02/raw/$($Receipt.file)"
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash -ne $Receipt.sha256) {
        throw "Second-environment receipt hash mismatch: $($Receipt.file)"
    }
}
Write-Output "PASS: 39 retained records resolve to $($ReceiptFiles.Count) distinct clean-run receipts; 31 comparison links and execution-scope records match; $($SecondRun.receipts.Count) second-environment receipts verified."

# Current scientific dispositions are separate from the historical labels above.
$Current = Get-Content -Raw (Resolve-EvidenceFile "artifact/contract-audit-20260916/CURRENT-DISPOSITIONS.json") | ConvertFrom-Json
if ($Current.rows.Count -ne 9 -or $Current.main_counts.DIRECT -ne 1 -or
    $Current.main_counts.CONDITIONAL -ne 4 -or $Current.main_counts.UNRESOLVED -ne 2 -or
    $Current.main_counts.POLICY_CONTRAST -ne 1 -or $Current.extension_counts.CONDITIONAL -ne 1 -or
    $Current.independent_experimental_replication -ne $false) { throw "Current disposition/scope drifted" }
$ReturnPath = Resolve-EvidenceFile "review/contract-review-v2-return-20260916/received-review.txt"
if ((Get-FileHash -Algorithm SHA256 $ReturnPath).Hash -ne $Current.raw_return_sha256) {
    throw "Returned independent review hash mismatch"
}

$RequiredEvidence = @(
    "artifact\runs\minimal-repair-validation\raw\maf-python.json",
    "artifact\runs\minimal-repair-validation\raw\maf-go-current.log",
    "artifact\runs\minimal-repair-validation\raw\maf-go-patched.log",
    "artifact\runs\minimal-repair-validation\raw\google-adk.json",
    "artifact\runs\minimal-repair-validation\raw\llamaindex.json",
    "artifact\extension\raw\beeai-mcp-baseline.json",
    "artifact\extension\raw\beeai-mcp-source-patched.json",
    "artifact\saner2027\DISCOVERY-PROVENANCE.md",
    "artifact\saner2027\NATIVE-TEST-SCOPE.md",
    "artifact\protocol\CONFORMING-EVIDENCE-COVERAGE.md"
    "artifact\probes\minimal-repair-validation\python_repair_validation.py"
    "artifact\probes\minimal-repair-validation\maf_go_repair_validation_test.go"
    "scripts\audit_packaged_evidence.py"
    "scripts\generate_systematic_failure_matrix.py"
    "scripts\validate_systematic_failure_matrix.py"
    "scripts\validate_reuse_extension.py"
    "scripts\validate_failure_status_protocol.py"
    "protocol\failure-status-preservation-test-case.schema.json"
    "protocol\failure-status-boundary-decision-v2.schema.json"
)
foreach ($Relative in $RequiredEvidence) {
    if (-not (Test-Path -LiteralPath (Join-Path $Root $Relative))) {
        throw "Missing claim evidence: $Relative"
    }
}

$ClaimEvidencePath = Join-Path $Root "artifact\saner2027\CLAIM-EVIDENCE.csv"
$ClaimEvidence = @(Import-Csv -LiteralPath $ClaimEvidencePath)
$ExpectedClaimIds = 1..15 | ForEach-Object { "C$_" }
$ActualClaimIds = @($ClaimEvidence.claim_id | Sort-Object)
if ((Compare-Object $ExpectedClaimIds $ActualClaimIds).Count -ne 0) {
    throw "Claim-evidence index must contain exactly C1 through C15"
}
foreach ($Claim in $ClaimEvidence) {
    foreach ($Column in @("registration", "execution", "source_or_contract")) {
        $References = @($Claim.$Column -split ";" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
        foreach ($Reference in $References) {
            $Candidate = Join-Path $Root $Reference
            if ($Reference.IndexOfAny([char[]]"*?") -ge 0) {
                if (@(Get-ChildItem -Path $Candidate -ErrorAction SilentlyContinue).Count -eq 0) {
                    throw "Unresolved claim-evidence pattern $($Claim.claim_id)/${Column}: $Reference"
                }
            } elseif (-not (Test-Path -LiteralPath $Candidate)) {
                throw "Missing claim-evidence target $($Claim.claim_id)/${Column}: $Reference"
            }
        }
    }
}

$NativeScopePath = Join-Path $Root "artifact\saner2027\NATIVE-TEST-SCOPE.md"
$NativeRows = @(Get-Content -LiteralPath $NativeScopePath | Where-Object { $_ -match '^\| P\d+-\d+ \|' })
if ($NativeRows.Count -ne 8) { throw "Expected eight native-test scope rows; found $($NativeRows.Count)" }
$ExpectedScope = @{
    "nearby-consumer test" = 4
    "carrier-only coverage" = 2
    "no nearby native test" = 2
}
foreach ($Category in $ExpectedScope.Keys) {
    $Actual = @($NativeRows | Where-Object { $_ -match "\| $([regex]::Escape($Category)) \|" }).Count
    if ($Actual -ne $ExpectedScope[$Category]) {
        throw "Native-test scope $Category drifted: expected $($ExpectedScope[$Category]), found $Actual"
    }
}

$TargetProjection = Get-Content -LiteralPath (Join-Path $Root "artifact\target-construction-validation\RESULTS.json") -Raw | ConvertFrom-Json
if ($TargetProjection.status -ne "PASS" -or
    $TargetProjection.intervention.wrapper_changed -ne $false -or
    $TargetProjection.wrapper_contract.native_test_passed -ne $true -or
    $TargetProjection.wrapper_contract.go_error_is_nil -ne $true -or
    $TargetProjection.wrapper_contract.raw_mcp_result_preserved -ne $true -or
    $TargetProjection.wrapper_contract.raw_is_error_preserved -ne $true -or
    $TargetProjection.policy.limit_0_stop_after -ne 1 -or
    $TargetProjection.policy.limit_1_stop_after -ne 2 -or
    $TargetProjection.policy.limit_3_stop_after -ne 4 -or
    $TargetProjection.native_packages.tool_mcptool -ne "PASS" -or
    $TargetProjection.native_packages.agent_harness_toolautocall -ne "PASS") {
    throw "MAF Go target-construction validation drifted"
}

$Followup = Get-Content -LiteralPath (Join-Path $Root "artifact\focused-followup\RESULTS.json") -Raw | ConvertFrom-Json
if ($Followup.status -ne "PASS" -or $Followup.go_target_cells -ne 90 -or
    $Followup.same_as_wrapper -ne 90 -or $Followup.wrapper_unchanged -ne $true -or
    $Followup.FC1_connected_conditions -ne 3 -or $Followup.FC2_original_conditions -ne 4) {
    throw "Focused follow-up scope drifted"
}
foreach ($Entry in $Followup.raw_sha256.PSObject.Properties) {
    $Actual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Resolve-EvidenceFile $Entry.Name)).Hash
    if ($Actual -ne $Entry.Value) { throw "Focused follow-up raw hash mismatch: $($Entry.Name)" }
}

$GoTracePath = Resolve-EvidenceFile "artifact/go-counter-trace/RESULTS.json"
$GoTrace = Get-Content -LiteralPath $GoTracePath -Raw | ConvertFrom-Json
if ($GoTrace.status -ne "PASS" -or $GoTrace.cells_per_variant -ne 90 -or
    $GoTrace.total_traced_executions -ne 270 -or
    $GoTrace.same_decision_failure_cells -ne 39 -or
    $GoTrace.same_decision_divergent_any_step -ne 39 -or
    $GoTrace.same_decision_divergent_final_counter -ne 21) {
    throw "MAF Go native counter trace summary drifted"
}
foreach ($VariantName in @("original", "wrapper_edit", "target_edit")) {
    $V = $GoTrace.variants.$VariantName
    $JsonActual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Resolve-EvidenceFile $V.traces_json)).Hash
    $LogActual = (Get-FileHash -Algorithm SHA256 -LiteralPath (Resolve-EvidenceFile $V.traces_log)).Hash
    if ($JsonActual -ne $V.traces_json_sha256) { throw "Go trace JSON hash mismatch: $VariantName" }
    if ($LogActual -ne $V.traces_log_sha256) { throw "Go trace log hash mismatch: $VariantName" }
}

Write-Output "PASS: manifest, C1-C15 links, historical 39=31+8 roster, four affected clusters, five intervention evidence sets, target-construction alternative, execution-scope bookkeeping, native-test scope, focused follow-up, 270 native Go counter traces, and generated counts verified."
