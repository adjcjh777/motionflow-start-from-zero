param(
    [string]$VaultRoot = 'F:\Obsidian-vault\RL\RL\多目视频动作提取',
    [string]$DepthAuditPath = 'D:\WSL_workspace\about_eassys\motionflow-start-from-zero\tmp\gvhmr_depth_audit.json',
    [string]$JsonOut = 'D:\WSL_workspace\about_eassys\motionflow-start-from-zero\tmp\motionflow_graph_audit.json'
)

$ErrorActionPreference = 'Stop'
$graphPath = Join-Path $VaultRoot 'MotionFlow论文知识图谱.md'
$allMarkdown = @(Get-ChildItem -LiteralPath $VaultRoot -Filter '*.md' -Recurse -File)

$knownTargets = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
foreach ($file in $allMarkdown) {
    [void]$knownTargets.Add($file.BaseName)
    $relative = [IO.Path]::GetRelativePath($VaultRoot, $file.FullName) -replace '\\', '/'
    [void]$knownTargets.Add(($relative -replace '\.md$', ''))
}

$fileResults = @()
foreach ($file in $allMarkdown) {
    $text = Get-Content -LiteralPath $file.FullName -Raw -Encoding UTF8
    $errors = [System.Collections.Generic.List[string]]::new()
    $broken = [System.Collections.Generic.List[string]]::new()

    foreach ($match in [regex]::Matches($text, '\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')) {
        $target = $match.Groups[1].Value.Trim() -replace '\\', '/'
        $target = $target -replace '\.md$', ''
        if (-not $knownTargets.Contains($target) -and -not $knownTargets.Contains([IO.Path]::GetFileName($target))) {
            if (-not $broken.Contains($target)) { $broken.Add($target) }
        }
    }
    if ($broken.Count -gt 0) { $errors.Add("unresolved wikilinks: $($broken -join ', ')") }

    $backtickFences = ([regex]::Matches($text, '(?m)^\s*```')).Count
    $tildeFences = ([regex]::Matches($text, '(?m)^\s*~~~')).Count
    $mathFences = ([regex]::Matches($text, '(?m)^\s*\$\$\s*$')).Count
    if (($backtickFences % 2) -ne 0) { $errors.Add("odd backtick fence count: $backtickFences") }
    if (($tildeFences % 2) -ne 0) { $errors.Add("odd tilde fence count: $tildeFences") }
    if (($mathFences % 2) -ne 0) { $errors.Add("odd math fence count: $mathFences") }
    if ($text.Contains([char]0xFFFD)) { $errors.Add('Unicode replacement character') }
    if ($text -match '\*\*\* Begin Patch|\*\*\* End Patch|<<<<<<<|>>>>>>>') { $errors.Add('patch or merge marker') }

    $fileResults += [pscustomobject]@{
        path = $file.FullName
        bytes = $file.Length
        lines = @($text -split "`r?`n").Count
        wikilinks = ([regex]::Matches($text, '\[\[')).Count
        brokenLinks = @($broken)
        pass = ($errors.Count -eq 0)
        errors = @($errors)
    }
}

$graphText = Get-Content -LiteralPath $graphPath -Raw -Encoding UTF8
$depthAudit = Get-Content -LiteralPath $DepthAuditPath -Raw -Encoding UTF8 | ConvertFrom-Json
$expectedPaperTitles = @($depthAudit.results | ForEach-Object title)
$missingPaperNodes = @($expectedPaperTitles | Where-Object { $graphText -notmatch "\[\[$([regex]::Escape($_))\]\]" })

$conceptFiles = @(Get-ChildItem -LiteralPath (Join-Path $VaultRoot '概念') -Filter '*.md' -File)
$missingConceptNodes = @($conceptFiles | Where-Object { $graphText -notmatch "\[\[$([regex]::Escape($_.BaseName))\]\]" } | ForEach-Object BaseName)

$graphErrors = [System.Collections.Generic.List[string]]::new()
if ($expectedPaperTitles.Count -ne 26) { $graphErrors.Add("depth audit paper count is $($expectedPaperTitles.Count), expected 26") }
if ($missingPaperNodes.Count -gt 0) { $graphErrors.Add("missing paper graph nodes: $($missingPaperNodes -join ', ')") }
if ($conceptFiles.Count -ne 12) { $graphErrors.Add("concept file count is $($conceptFiles.Count), expected 12") }
if ($missingConceptNodes.Count -gt 0) { $graphErrors.Add("missing concept graph nodes: $($missingConceptNodes -join ', ')") }
if ($graphText -notmatch '(?m)^paper_nodes:\s*26\s*$') { $graphErrors.Add('frontmatter paper_nodes is not 26') }
if ($graphText -notmatch '(?m)^concept_nodes:\s*12\s*$') { $graphErrors.Add('frontmatter concept_nodes is not 12') }

$summary = [pscustomobject]@{
    generatedAt = (Get-Date).ToString('o')
    markdownFiles = $allMarkdown.Count
    paperNodes = $expectedPaperTitles.Count
    conceptNodes = $conceptFiles.Count
    totalBytes = ($fileResults | Measure-Object bytes -Sum).Sum
    totalLines = ($fileResults | Measure-Object lines -Sum).Sum
    totalWikilinks = ($fileResults | Measure-Object wikilinks -Sum).Sum
    brokenWikilinks = @($fileResults | ForEach-Object brokenLinks).Count
    failingFiles = @($fileResults | Where-Object { -not $_.pass }).Count
    mermaidBlocks = ([regex]::Matches($graphText, '(?m)^(?:```|~~~)mermaid\s*$')).Count
    missingPaperNodes = $missingPaperNodes
    missingConceptNodes = $missingConceptNodes
    graphPass = ($graphErrors.Count -eq 0)
    graphErrors = @($graphErrors)
    pass = (($graphErrors.Count -eq 0) -and (@($fileResults | Where-Object { -not $_.pass }).Count -eq 0))
    files = $fileResults
}

$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $JsonOut -Encoding UTF8
$summary | Select-Object markdownFiles,paperNodes,conceptNodes,totalBytes,totalLines,totalWikilinks,brokenWikilinks,failingFiles,mermaidBlocks,graphPass,pass | Format-List
if (-not $summary.pass) { exit 1 }
