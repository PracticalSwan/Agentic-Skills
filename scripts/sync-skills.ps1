[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$SourceRoot = "",
    [string]$CodexRoot = "",
    [string]$SharedRoot = "",
    [string]$ClaudeRoot = "",
    [switch]$SkipCodex,
    [switch]$SkipShared,
    [switch]$SkipClaude
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# Resolve the three user-global destinations from the active profile. Do not
# hard-code a machine account in this public maintenance script.
$profileRoot = [Environment]::GetEnvironmentVariable('USERPROFILE')
if ([string]::IsNullOrWhiteSpace($profileRoot)) {
    $profileRoot = [Environment]::GetFolderPath([System.Environment+SpecialFolder]::UserProfile)
}
if ([string]::IsNullOrWhiteSpace($profileRoot)) {
    throw "Unable to resolve the current user's profile directory."
}
$profileRoot = [System.IO.Path]::GetFullPath($profileRoot)

if ([string]::IsNullOrWhiteSpace($CodexRoot)) {
    $CodexRoot = Join-Path $profileRoot '.codex\skills'
}
if ([string]::IsNullOrWhiteSpace($SharedRoot)) {
    $SharedRoot = Join-Path $profileRoot '.agents\skills'
}
if ([string]::IsNullOrWhiteSpace($ClaudeRoot)) {
    $ClaudeRoot = Join-Path $profileRoot '.claude\skills'
}

# Other skill roots are promotion sources only, never downstream destinations.
$script:allowedDownstreamRoots = @(
    (Join-Path $profileRoot '.agents\skills'),
    (Join-Path $profileRoot '.codex\skills'),
    (Join-Path $profileRoot '.claude\skills'),
    (Join-Path (Join-Path $profileRoot '.agents\skills') 'superpowers')
)

# These exact maintained-skill names were retired by reviewed catalog
# consolidations. Report their downstream copies for reviewed retirement; this
# script never deletes skill folders.
$script:retiredCatalogSkills = @(
    'citation-management',
    'condition-based-waiting',
    'defense-in-depth',
    'doc',
    'frontend-skill',
    'gemini-interactions-api',
    'literature-review',
    'playwright',
    'premium-frontend-ui',
    'root-cause-tracing',
    'sharing-skills',
    'testing-anti-patterns',
    'testing-skills-with-subagents',
    'tavily-best-practices',
    'tavily-cli',
    'tavily-crawl',
    'tavily-dynamic-search',
    'tavily-extract',
    'tavily-map'
)

# Exact retired files inside skills that remain active. Report existing mirror
# copies for reviewed retirement without touching other downstream extras.
$script:retiredCatalogFiles = @(
    [pscustomobject]@{
        Skill = 'openai-docs'
        RelativePath = 'references/upgrading-to-gpt-5p6-sol.md'
        Reason = 'superseded documentation'
    }
)

# These official Superpowers entrypoints were consolidated into maintained
# companion skills or removed upstream in v7.1.0.
$script:retiredSuperpowers = @(
    'condition-based-waiting',
    'defense-in-depth',
    'root-cause-tracing',
    'sharing-skills',
    'testing-anti-patterns',
    'testing-skills-with-subagents'
)

function Get-NormalizedPath {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    return [System.IO.Path]::GetFullPath($Path)
}

function Get-Sha256Hex {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $sha256 = [System.Security.Cryptography.SHA256]::Create()
        try {
            $digest = $sha256.ComputeHash($stream)
            return [System.BitConverter]::ToString($digest).Replace('-', '')
        }
        finally {
            $sha256.Dispose()
        }
    }
    finally {
        $stream.Dispose()
    }
}

function Assert-ApprovedDownstreamRoot {
    param(
        [Parameter(Mandatory = $true)]
        [string]$TargetRoot
    )

    $normalizedTarget = (Get-NormalizedPath $TargetRoot).TrimEnd("\")

    $normalizedAllowedRoots = @(
        $script:allowedDownstreamRoots | ForEach-Object { (Get-NormalizedPath $_).TrimEnd("\") }
    )
    if ($normalizedAllowedRoots -contains $normalizedTarget) {
        Assert-NoReparsePointAncestors -Path $normalizedTarget
        return
    }

    throw "Refusing to sync to '$TargetRoot' because it is not one of the exact approved downstream targets: $([string]::Join(', ', $script:allowedDownstreamRoots))."
}

function Assert-SelectedMirrorRoot {
    param([string]$Path, [string]$ProfileRelativePath, [string]$Label)

    $expected = Get-NormalizedPath (Join-Path $profileRoot $ProfileRelativePath)
    if (-not [string]::Equals($Path, $expected, [StringComparison]::OrdinalIgnoreCase)) {
        throw "$Label sync requires its own global mirror '$expected'; got '$Path'."
    }
    Assert-ApprovedDownstreamRoot -TargetRoot $Path
    if (-not (Test-Path -LiteralPath $Path -PathType Container)) {
        throw "$Label mirror '$Path' does not exist as a directory."
    }
}

function Assert-NoReparsePointAncestors {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $currentPath = Get-NormalizedPath $Path
    while (-not [string]::IsNullOrWhiteSpace($currentPath)) {
        if (Test-Path -LiteralPath $currentPath) {
            $item = Get-Item -LiteralPath $currentPath -Force
            if (($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
                throw "Refusing a path with a reparse-point ancestor: $($item.FullName)"
            }
        }

        $parentPath = Split-Path -Parent $currentPath
        if ([string]::IsNullOrWhiteSpace($parentPath) -or $parentPath -eq $currentPath) {
            break
        }
        $currentPath = $parentPath
    }
}

function Assert-WithinRoot {
    param(
        [Parameter(Mandatory = $true)]
        [string]$CandidatePath,
        [Parameter(Mandatory = $true)]
        [string]$RootPath
    )

    $normalizedRoot = (Get-NormalizedPath $RootPath).TrimEnd("\")
    $normalizedCandidate = Get-NormalizedPath $CandidatePath

    if (-not $normalizedCandidate.StartsWith("$normalizedRoot\", [System.StringComparison]::OrdinalIgnoreCase) -and
        $normalizedCandidate -ne $normalizedRoot) {
        throw "Refusing to touch '$normalizedCandidate' because it is outside '$normalizedRoot'."
    }
}

function Get-SkillSet {
    param(
        [Parameter(Mandatory = $true)]
        [string]$RootPath,
        [Parameter(Mandatory = $true)]
        [string[]]$CopiedOfficialNames
    )

    # Match the catalog builder: only top-level skill folders represented by
    # SKILL.md paths in the Git index are publishable. Filesystem discovery
    # would also sync ignored overlays and unrelated untracked personal skills.
    $trackedSkillPaths = @(& git -C $RootPath ls-files --cached -- '*/SKILL.md')
    if ($LASTEXITCODE -ne 0) {
        throw "Unable to list Git-indexed skills under '$RootPath'."
    }

    $skillDirs = @(
        foreach ($relativePath in $trackedSkillPaths) {
            if ($relativePath -notmatch '^([^/]+)/SKILL\.md$') {
                continue
            }

            $skillName = $Matches[1]
            if ($skillName.StartsWith('.')) {
                continue
            }

            $skillPath = Join-Path $RootPath $skillName
            $skillFile = Join-Path $skillPath 'SKILL.md'
            if (-not (Test-Path -LiteralPath $skillFile -PathType Leaf)) {
                continue
            }

            Get-Item -LiteralPath $skillPath
        }
    )

    return [pscustomobject]@{
        Maintained = @($skillDirs | Where-Object { $CopiedOfficialNames -notcontains $_.Name } | Sort-Object Name)
        CopiedOfficial = @($skillDirs | Where-Object { $CopiedOfficialNames -contains $_.Name } | Sort-Object Name)
    }
}

function Sync-SkillFolders {
    param(
        [Parameter(Mandatory = $true)]
        [System.IO.DirectoryInfo[]]$SkillDirs,
        [Parameter(Mandatory = $true)]
        [string]$TargetRoot,
        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    Assert-ApprovedDownstreamRoot -TargetRoot $TargetRoot

    if (-not (Test-Path -LiteralPath $TargetRoot)) {
        throw "Target root '$TargetRoot' does not exist."
    }

    $synced = New-Object System.Collections.Generic.List[string]
    $copiedFiles = 0
    $createdDirectories = 0

    foreach ($skillDir in $SkillDirs) {
        Assert-NoReparsePointAncestors -Path $skillDir.FullName
        $targetSkillPath = Join-Path $TargetRoot $skillDir.Name
        Assert-WithinRoot -CandidatePath $targetSkillPath -RootPath $TargetRoot

        if (Test-Path -LiteralPath $targetSkillPath) {
            $targetItem = Get-Item -LiteralPath $targetSkillPath -Force
            if (-not $targetItem.PSIsContainer) {
                throw "Target skill path '$targetSkillPath' exists but is not a directory."
            }
        }
        elseif ($PSCmdlet.ShouldProcess($targetSkillPath, "Create $Label skill directory")) {
            [System.IO.Directory]::CreateDirectory($targetSkillPath) | Out-Null
            $createdDirectories++
        }
        Assert-NoReparsePointAncestors -Path $targetSkillPath

        $trackedSourcePaths = @(& git -C $workspaceRoot ls-files --cached -- "$($skillDir.Name)/")
        if ($LASTEXITCODE -ne 0) {
            throw "Unable to list Git-indexed files for skill '$($skillDir.Name)'."
        }
        $sourceFiles = @(
            foreach ($relativeSourcePath in $trackedSourcePaths) {
                $prefix = "$($skillDir.Name)/"
                if (-not $relativeSourcePath.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
                    continue
                }
                $sourceRelativePath = $relativeSourcePath.Substring($prefix.Length).Replace('/', '\')
                $sourcePath = Join-Path $skillDir.FullName $sourceRelativePath
                if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
                    throw "Git-indexed source file '$sourcePath' is missing."
                }
                Assert-WithinRoot -CandidatePath $sourcePath -RootPath $skillDir.FullName
                Assert-NoReparsePointAncestors -Path $sourcePath
                Get-Item -LiteralPath $sourcePath -Force
            }
        ) | Sort-Object FullName
        foreach ($sourceFile in $sourceFiles) {
            $relativePath = $sourceFile.FullName.Substring($skillDir.FullName.Length).TrimStart('\')
            $targetFilePath = Join-Path $targetSkillPath $relativePath
            Assert-WithinRoot -CandidatePath $targetFilePath -RootPath $TargetRoot

            $targetParent = Split-Path -Parent $targetFilePath
            $missingParents = New-Object System.Collections.Generic.Stack[string]
            $cursor = $targetParent
            while (-not (Test-Path -LiteralPath $cursor)) {
                Assert-WithinRoot -CandidatePath $cursor -RootPath $TargetRoot
                $missingParents.Push($cursor)
                $parent = Split-Path -Parent $cursor
                if ([string]::IsNullOrWhiteSpace($parent) -or $parent -eq $cursor) {
                    throw "Unable to resolve a safe parent for '$targetFilePath'."
                }
                $cursor = $parent
            }
            Assert-NoReparsePointAncestors -Path $cursor
            $existingParent = Get-Item -LiteralPath $cursor -Force
            if (-not $existingParent.PSIsContainer) {
                throw "Target parent '$cursor' is not a directory."
            }

            while ($missingParents.Count -gt 0) {
                $directoryPath = $missingParents.Pop()
                if ($PSCmdlet.ShouldProcess($directoryPath, "Create $Label skill directory")) {
                    [System.IO.Directory]::CreateDirectory($directoryPath) | Out-Null
                    $createdDirectories++
                }
            }

            if (Test-Path -LiteralPath $targetFilePath) {
                $existingTarget = Get-Item -LiteralPath $targetFilePath -Force
                if ($existingTarget.PSIsContainer -or
                    (($existingTarget.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)) {
                    throw "Target file '$targetFilePath' is a directory or reparse point."
                }
            }

            $sourceHash = Get-Sha256Hex -Path $sourceFile.FullName
            $needsCopy = $true
            if (Test-Path -LiteralPath $targetFilePath -PathType Leaf) {
                $existingHash = Get-Sha256Hex -Path $targetFilePath
                $needsCopy = $sourceHash -cne $existingHash
            }

            if (-not $needsCopy) {
                continue
            }

            # A hard-linked target can share its contents with an unrelated file.
            Assert-NoReparsePointAncestors -Path $targetFilePath
            if (Test-Path -LiteralPath $targetFilePath) {
                $targetBeforeCopy = Get-Item -LiteralPath $targetFilePath -Force
                if ($targetBeforeCopy.PSIsContainer -or $targetBeforeCopy.LinkType -eq 'HardLink') {
                    throw "Refusing to overwrite a directory or hard-linked mirror file: '$targetFilePath'."
                }
            }

            if ($PSCmdlet.ShouldProcess($targetFilePath, "Sync $Label source file")) {
                [System.IO.File]::Copy($sourceFile.FullName, $targetFilePath, $true)
                $targetHash = Get-Sha256Hex -Path $targetFilePath
                if ($sourceHash -cne $targetHash) {
                    throw "Hash verification failed after copying '$targetFilePath'."
                }
                $copiedFiles++
            }
        }

        $synced.Add($skillDir.Name) | Out-Null
    }

    return [pscustomobject]@{
        Skills = $synced.ToArray()
        SkillCount = $synced.Count
        CopiedFiles = $copiedFiles
        CreatedDirectories = $createdDirectories
    }
}

function Get-RetirementCandidates {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$SkillNames,
        [Parameter(Mandatory = $true)]
        [string]$TargetRoot,
        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    Assert-ApprovedDownstreamRoot -TargetRoot $TargetRoot
    $candidates = New-Object System.Collections.Generic.List[object]

    foreach ($skillName in @($SkillNames | Sort-Object -Unique)) {
        if ($skillName -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$') {
            throw "Refusing to prune invalid skill folder name '$skillName'."
        }
        $targetSkillPath = Join-Path $TargetRoot $skillName
        Assert-WithinRoot -CandidatePath $targetSkillPath -RootPath $TargetRoot
        if (Test-Path -LiteralPath $targetSkillPath) {
            Assert-NoReparsePointAncestors -Path $targetSkillPath
            $candidates.Add([pscustomobject]@{
                Name = $skillName
                Path = $targetSkillPath
                Reason = $Label
            }) | Out-Null
        }
    }

    return $candidates.ToArray()
}

function Get-FileRetirementCandidates {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SourceRoot,
        [Parameter(Mandatory = $true)]
        [System.IO.DirectoryInfo[]]$MaintainedSkills,
        [Parameter(Mandatory = $true)]
        [string]$TargetRoot,
        [Parameter(Mandatory = $true)]
        [string]$Label
    )

    Assert-ApprovedDownstreamRoot -TargetRoot $TargetRoot
    $candidates = New-Object System.Collections.Generic.List[object]

    foreach ($entry in $script:retiredCatalogFiles) {
        if ($entry.Skill -notmatch '^[a-z0-9]+(?:-[a-z0-9]+)*$' -or
            $entry.RelativePath -notmatch '^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)+$' -or
            $entry.RelativePath.Split('/') -contains '..') {
            throw "Refusing invalid retired catalog file '$($entry.Skill)/$($entry.RelativePath)'."
        }

        if (@($MaintainedSkills | Where-Object { $_.Name -ceq $entry.Skill }).Count -ne 1) {
            throw "Retired file '$($entry.Skill)/$($entry.RelativePath)' must belong to one maintained skill."
        }

        $relativePath = "$($entry.Skill)/$($entry.RelativePath)"
        $sourcePath = Join-Path $SourceRoot ($relativePath.Replace('/', '\'))
        $trackedSourcePaths = @(& git -C $SourceRoot ls-files --cached -- $relativePath)
        if ($LASTEXITCODE -ne 0) {
            throw "Unable to verify retired source file '$relativePath'."
        }
        if ($trackedSourcePaths -contains $relativePath -or (Test-Path -LiteralPath $sourcePath)) {
            throw "Retired source file '$sourcePath' is still present or indexed."
        }

        $targetPath = Join-Path $TargetRoot ($relativePath.Replace('/', '\'))
        Assert-WithinRoot -CandidatePath $targetPath -RootPath $TargetRoot
        Assert-NoReparsePointAncestors -Path $targetPath
        if (-not (Test-Path -LiteralPath $targetPath)) {
            continue
        }

        $targetItem = Get-Item -LiteralPath $targetPath -Force
        if ($targetItem.PSIsContainer -or
            (($targetItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)) {
            throw "Retired file candidate '$targetPath' is a directory or reparse point."
        }

        $candidates.Add([pscustomobject]@{
            Skill = $entry.Skill
            RelativePath = $entry.RelativePath
            Path = $targetPath
            Destination = $Label
            Reason = $entry.Reason
        }) | Out-Null
    }

    return $candidates.ToArray()
}

$defaultSourceRoot = Join-Path (Split-Path -Parent $PSCommandPath) ".."
if ([string]::IsNullOrWhiteSpace($SourceRoot)) {
    $SourceRoot = $defaultSourceRoot
}

$workspaceRoot = Get-NormalizedPath $SourceRoot
$codexRootPath = Get-NormalizedPath $CodexRoot
$sharedRootPath = Get-NormalizedPath $SharedRoot
$claudeRootPath = Get-NormalizedPath $ClaudeRoot
$sharedSuperpowersRoot = Join-Path $sharedRootPath "superpowers"

if (-not (Test-Path -LiteralPath $workspaceRoot)) {
    throw "Source root '$workspaceRoot' does not exist."
}

# Verify all enabled destinations before copying to any of them.
if (-not $SkipCodex) {
    Assert-SelectedMirrorRoot -Path $codexRootPath -ProfileRelativePath '.codex\skills' -Label 'Codex'
}
if (-not $SkipShared) {
    Assert-SelectedMirrorRoot -Path $sharedRootPath -ProfileRelativePath '.agents\skills' -Label 'Shared'
    Assert-ApprovedDownstreamRoot -TargetRoot $sharedSuperpowersRoot
    if (-not (Test-Path -LiteralPath $sharedSuperpowersRoot -PathType Container)) {
        throw "Shared superpowers root '$sharedSuperpowersRoot' does not exist as a directory."
    }
}
if (-not $SkipClaude) {
    Assert-SelectedMirrorRoot -Path $claudeRootPath -ProfileRelativePath '.claude\skills' -Label 'Claude'
}

$registryPath = Join-Path $workspaceRoot "scripts\skill-registry.json"
if (-not (Test-Path -LiteralPath $registryPath)) {
    throw "Skill registry '$registryPath' does not exist."
}

$registry = Get-Content -LiteralPath $registryPath -Raw | ConvertFrom-Json
$copiedOfficialNames = @($registry.copied_official_superpowers)
$codexSystemManagedNames = @($registry.codex_system_managed_skills)
if ($copiedOfficialNames.Count -eq 0) {
    throw "Skill registry '$registryPath' does not define copied_official_superpowers."
}

$skillSet = Get-SkillSet -RootPath $workspaceRoot -CopiedOfficialNames $copiedOfficialNames
$codexMaintained = @(
    $skillSet.Maintained |
        Where-Object { $codexSystemManagedNames -notcontains $_.Name } |
        Sort-Object Name
)

$summary = [ordered]@{
    retirement_note = "No downstream files or skill folders are removed by this script. Review exact candidates with the host skill-maintenance workflow."
    source = [ordered]@{
        root = $workspaceRoot
        maintained_count = $skillSet.Maintained.Count
        copied_official_count = $skillSet.CopiedOfficial.Count
    }
    codex = [ordered]@{
        root = $codexRootPath
        synced_maintained = @()
        skipped_system_managed = @(
            $skillSet.Maintained |
                Where-Object { $codexSystemManagedNames -contains $_.Name } |
                Select-Object -ExpandProperty Name
        )
        retirement_candidates = @()
        file_retirement_candidates = @()
        synced_file_count = 0
        created_directory_count = 0
    }
    shared = [ordered]@{
        root = $sharedRootPath
        synced_maintained = @()
        synced_superpowers = @()
        skipped_system_managed = @($skillSet.Maintained | Where-Object { $codexSystemManagedNames -contains $_.Name } | Select-Object -ExpandProperty Name)
        retirement_candidates = @()
        file_retirement_candidates = @()
        synced_file_count = 0
        created_directory_count = 0
    }
    claude = [ordered]@{
        root = $claudeRootPath
        synced_maintained = @()
        skipped_superpowers = @($skillSet.CopiedOfficial | Select-Object -ExpandProperty Name)
        retirement_candidates = @()
        file_retirement_candidates = @()
        synced_file_count = 0
        created_directory_count = 0
    }
}

if (-not $SkipCodex) {
    $summary.codex.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $copiedOfficialNames `
            -TargetRoot $codexRootPath `
            -Label "top-level Codex Superpower"
    )
    $summary.codex.file_retirement_candidates += @(
        Get-FileRetirementCandidates `
            -SourceRoot $workspaceRoot `
            -MaintainedSkills $skillSet.Maintained `
            -TargetRoot $codexRootPath `
            -Label 'Codex'
    )
    $summary.codex.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $script:retiredCatalogSkills `
            -TargetRoot $codexRootPath `
            -Label "retired catalog"
    )
    $codexSync = Sync-SkillFolders `
        -SkillDirs $codexMaintained `
        -TargetRoot $codexRootPath `
        -Label "Codex maintained"
    $summary.codex.synced_maintained = @($codexSync.Skills)
    $summary.codex.synced_file_count = $codexSync.CopiedFiles
    $summary.codex.created_directory_count = $codexSync.CreatedDirectories
}

if (-not $SkipShared) {
    $summary.shared.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $copiedOfficialNames `
            -TargetRoot $sharedRootPath `
            -Label "top-level shared Superpower"
    )
    $summary.shared.file_retirement_candidates += @(
        Get-FileRetirementCandidates `
            -SourceRoot $workspaceRoot `
            -MaintainedSkills $skillSet.Maintained `
            -TargetRoot $sharedRootPath `
            -Label 'Shared-agent'
    )
    $summary.shared.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $codexSystemManagedNames `
            -TargetRoot $sharedRootPath `
            -Label "stale shared Codex system-shadow"
    )
    $summary.shared.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $script:retiredSuperpowers `
            -TargetRoot $sharedSuperpowersRoot `
            -Label "retired shared Superpower"
    )
    $summary.shared.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $script:retiredCatalogSkills `
            -TargetRoot $sharedRootPath `
            -Label "retired catalog"
    )
    $sharedMaintained = @($skillSet.Maintained | Where-Object { $codexSystemManagedNames -notcontains $_.Name })
    $sharedMaintainedSync = Sync-SkillFolders -SkillDirs $sharedMaintained -TargetRoot $sharedRootPath -Label "Shared maintained"
    $sharedSuperpowerSync = Sync-SkillFolders -SkillDirs $skillSet.CopiedOfficial -TargetRoot $sharedSuperpowersRoot -Label "Shared superpower"
    $summary.shared.synced_maintained = @($sharedMaintainedSync.Skills)
    $summary.shared.synced_superpowers = @($sharedSuperpowerSync.Skills)
    $summary.shared.synced_file_count = $sharedMaintainedSync.CopiedFiles + $sharedSuperpowerSync.CopiedFiles
    $summary.shared.created_directory_count = $sharedMaintainedSync.CreatedDirectories + $sharedSuperpowerSync.CreatedDirectories
}

if (-not $SkipClaude) {
    $summary.claude.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $copiedOfficialNames `
            -TargetRoot $claudeRootPath `
            -Label "top-level Claude Superpower"
    )
    $summary.claude.file_retirement_candidates += @(
        Get-FileRetirementCandidates `
            -SourceRoot $workspaceRoot `
            -MaintainedSkills $skillSet.Maintained `
            -TargetRoot $claudeRootPath `
            -Label 'Claude'
    )
    $summary.claude.retirement_candidates += @(
        Get-RetirementCandidates `
            -SkillNames $script:retiredCatalogSkills `
            -TargetRoot $claudeRootPath `
            -Label "retired catalog"
    )
    $claudeSync = Sync-SkillFolders -SkillDirs $skillSet.Maintained -TargetRoot $claudeRootPath -Label "Claude maintained"
    $summary.claude.synced_maintained = @($claudeSync.Skills)
    $summary.claude.synced_file_count = $claudeSync.CopiedFiles
    $summary.claude.created_directory_count = $claudeSync.CreatedDirectories
}

$summary | ConvertTo-Json -Depth 5
