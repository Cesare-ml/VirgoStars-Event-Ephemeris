# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Dataset,
    [Parameter(Mandatory)][string]$ManifestSha256,
    [Parameter(Mandatory)][string]$Wheel,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$Python = 'python',
    [string]$NodeBinding = (Join-Path $PSScriptRoot '..\bindings\event-node'),
    [string]$EventDataset,
    [string]$EventManifestSha256,
    [switch]$AllowPartial
)

$ErrorActionPreference = 'Stop'

function Invoke-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE" }
}

if ([bool]$EventDataset -ne [bool]$EventManifestSha256) {
    throw 'Provide both EventDataset and EventManifestSha256'
}
$datasetPath = (Resolve-Path -LiteralPath $Dataset).Path
$wheelPath = (Resolve-Path -LiteralPath $Wheel).Path
$nodeSource = (Resolve-Path -LiteralPath $NodeBinding).Path
$pythonCommand = (Get-Command $Python -CommandType Application).Source
if ([IO.Path]::GetFileName($wheelPath) -notlike 'vs_event_ephemeris-*.whl') {
    throw 'Provide a local vs-event-ephemeris wheel built from this checkout'
}
if (Test-Path -LiteralPath $OutputDirectory) { throw 'OutputDirectory must be new' }
$work = (New-Item -ItemType Directory -Path $OutputDirectory).FullName
$unpacked = (New-Item -ItemType Directory -Path (Join-Path $work 'wheel-unpacked')).FullName
$pythonDist = (New-Item -ItemType Directory -Path (Join-Path $work 'wheel')).FullName
$npmDist = (New-Item -ItemType Directory -Path (Join-Path $work 'npm')).FullName
$nodeOutput = Join-Path $work 'node-package'
$audit = Join-Path $work 'integration-audit.json'

Invoke-Checked $pythonCommand @('-m', 'wheel', 'unpack', $wheelPath, '--dest', $unpacked)
$unpackedRoots = @(Get-ChildItem -LiteralPath $unpacked -Directory)
if ($unpackedRoots.Count -ne 1) { throw 'Could not identify the unpacked wheel' }
$dataPath = Join-Path $unpackedRoots[0].FullName 'virgostars_events\data\aspect-mvp'
if (!(Test-Path -LiteralPath (Join-Path $unpackedRoots[0].FullName 'virgostars_events\_tt_aspects.py'))) {
    throw 'The supplied wheel lacks the TT dataset reader. Build it from this checkout.'
}

$auditArgs = @((Join-Path $PSScriptRoot 'verify_aspect_mvp_dataset.py'),
    '--dataset', $datasetPath, '--sha256', $ManifestSha256, '--report', $audit, '--stage-to', $dataPath)
if ($AllowPartial) { $auditArgs += '--allow-partial' }
Invoke-Checked $pythonCommand $auditArgs
$auditSha = (Get-FileHash -LiteralPath $audit -Algorithm SHA256).Hash.ToLowerInvariant()
if ($EventDataset) {
    $eventPath = Join-Path (Split-Path $dataPath -Parent) 'event-mvp'
    $eventAudit = Join-Path $work 'event-integration-audit.json'
    Invoke-Checked $pythonCommand @((Join-Path $PSScriptRoot 'verify_event_mvp_packages.py'), 'stage',
        '--dataset', $EventDataset, '--sha256', $EventManifestSha256,
        '--aspects-sha256', $ManifestSha256, '--stage-to', $eventPath, '--report', $eventAudit)
    $eventAuditSha = (Get-FileHash -LiteralPath $eventAudit -Algorithm SHA256).Hash.ToLowerInvariant()
    $releaseEvidencePaths = @(
        (Join-Path $PSScriptRoot '..\docs\evidence\tt-mvp-reference-followup-2026-12-01.json'),
        (Join-Path $PSScriptRoot '..\docs\evidence\tt-release-ancient-1.1.0.json')
    )
    foreach ($releaseEvidencePath in $releaseEvidencePaths) {
        $releaseEvidence = Get-Content -LiteralPath $releaseEvidencePath -Raw | ConvertFrom-Json
        if ($EventManifestSha256 -eq $releaseEvidence.event_manifest_sha256 -and
            $ManifestSha256 -eq $releaseEvidence.aspect_manifest_sha256) {
            $licensePath = Join-Path $PSScriptRoot '..\LICENSE-DATA.md'
            Copy-Item -LiteralPath $licensePath -Destination (Split-Path $dataPath -Parent)
            break
        }
    }
}

Invoke-Checked 'node' @((Join-Path $nodeSource 'assemble-package.mjs'), $nodeOutput)
$npmData = (New-Item -ItemType Directory -Path (Join-Path $nodeOutput 'data')).FullName
Copy-Item -LiteralPath $dataPath -Destination $npmData -Recurse
if ($EventDataset) {
    Copy-Item -LiteralPath $eventPath -Destination $npmData -Recurse
    if ($licensePath) { Copy-Item -LiteralPath $licensePath -Destination $npmData }
}
Invoke-Checked $pythonCommand @('-m', 'wheel', 'pack', $unpackedRoots[0].FullName, '--dest-dir', $pythonDist)
Invoke-Checked 'npm.cmd' @('pack', $nodeOutput, '--offline', '--pack-destination', $npmDist)

$wheelOut = @(Get-ChildItem -LiteralPath $pythonDist -File -Filter '*.whl')
$npmOut = @(Get-ChildItem -LiteralPath $npmDist -File -Filter '*.tgz')
if ($wheelOut.Count -ne 1 -or $npmOut.Count -ne 1) { throw 'Expected one wheel and one npm tarball' }
$venv = Join-Path $work 'python-consumer'
Invoke-Checked $pythonCommand @('-m', 'venv', $venv)
$consumerPython = Join-Path $venv 'Scripts\python.exe'
Invoke-Checked $consumerPython @('-m', 'pip', 'install', '--no-index', '--no-deps', $wheelOut[0].FullName)
Invoke-Checked $consumerPython @((Join-Path $PSScriptRoot 'verify_installed_aspect_mvp.py'),
    '--audit', $audit, '--audit-sha256', $auditSha)
if ($EventDataset) {
    Invoke-Checked $consumerPython @((Join-Path $PSScriptRoot 'verify_event_mvp_packages.py'), 'wheel',
        '--audit', $eventAudit, '--audit-sha256', $eventAuditSha)
}

$consumer = (New-Item -ItemType Directory -Path (Join-Path $work 'npm-consumer')).FullName
Push-Location -LiteralPath $consumer
try {
    Invoke-Checked 'npm.cmd' @('install', '--offline', '--no-audit', '--no-fund', '--ignore-scripts', $npmOut[0].FullName)
    Invoke-Checked 'node' @((Join-Path $PSScriptRoot 'verify_installed_aspect_mvp.cjs'), $consumer, $audit, $auditSha)
    if ($EventDataset) {
        Invoke-Checked 'node' @((Join-Path $PSScriptRoot 'verify_installed_event_mvp.cjs'), $consumer, $eventAudit, $eventAuditSha)
    }
} finally {
    Pop-Location
}
Write-Output "Verified local bundles in $work"
