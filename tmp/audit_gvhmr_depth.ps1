param(
    [string]$VaultRoot = 'F:\Obsidian-vault\RL\RL\多目视频动作提取',
    [string]$ManifestPath = 'D:\WSL_workspace\about_eassys\motionflow-start-from-zero\tmp\obsidian_corpus_manifest.json',
    [string]$JsonOut = 'D:\WSL_workspace\about_eassys\motionflow-start-from-zero\tmp\gvhmr_depth_audit.json',
    [switch]$VerifyPdfHash
)

$ErrorActionPreference = 'Stop'

$noteMap = [ordered]@{
    '782K3QGU' = 'GVHMR原理、实现与多目视频动作提取扩展.md'
    'ZDW5Q8VG' = '论文\RoboWheel：从人类HOI视频到跨形态机器人学习.md'
    '2FBRHP4T' = '论文\HumanMM：多镜头视频世界坐标人体动作恢复.md'
    'FG8RGH9N' = 'MAMMA：无标记高精度多人动作捕捉——论文与代码解读.md'
    '2VKCNSW9' = '论文\PARE：部件注意力与遮挡鲁棒人体重建.md'
    '8XXPQJ9U' = '论文\DPVO：深度稀疏Patch视觉里程计.md'
    'Q3CIYKVS' = '论文\WHAM：世界坐标人体动作与接触感知轨迹恢复.md'
    'RDBMCWEU' = '论文\SLAHMR：人体与相机运动解耦的共享世界优化.md'
    'TEQDVTC5' = '论文\TRAM：动态人体遮罩、尺度恢复与世界轨迹.md'
    'UB6E66DM' = '论文\PACE：人体与相机运动的紧耦合批优化.md'
    'EIFWKD23' = '论文\WHAC：世界坐标SMPL-X与相机联合恢复.md'
    '7ZPRE52B' = '论文\Multi-shot HMR：跨切镜人体网格恢复.md'
    'H5392U2S' = '论文\LEAP-VO：长时点轨迹与动态场景视觉里程计.md'
    '4XECTVXX' = '论文\MVPose：跨视角多人匹配与3D姿态重建.md'
    '5FBXCCII' = '论文\4D Association：多目多人时空关联图.md'
    'BWIB3UIQ' = '论文\Learnable Triangulation：可学习多目人体三角化.md'
    'WC9WSCGY' = '论文\Look Ma：任意相机无标记全身表演捕捉.md'
    'WGM9H7NS' = '论文\MVGFormer：几何与外观解耦的多目姿态Transformer.md'
    'U4J6UW73' = '论文\AvatarPose：稀疏多目近距离交互人体姿态优化.md'
    '3YNNWPAC' = '论文\Epipolar Transformers：沿极线的跨视角特征融合.md'
    'CAYH66GF' = '论文\BeyondMimic：从动作跟踪到引导扩散人形控制.md'
    'YSRCS2YU' = '论文\Video2Policy：从互联网视频生成仿真任务与策略.md'
    '4CHLW9L4' = '论文\DROID-SLAM：可微稠密BA的深度视觉SLAM.md'
    'GRN6NVAM' = '论文\YOTO：单次人类视频示范到双臂扩散策略.md'
    'RTY5PR6T' = '论文\HaWoR：第一视角世界坐标手部动作恢复.md'
    '7C5PJZZ6' = '论文\ManipTrans：人手到灵巧手的两阶段残差迁移.md'
}

$manifest = Get-Content -LiteralPath $ManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$itemsByKey = @{}
foreach ($item in $manifest) { $itemsByKey[$item.key] = $item }

$requiredCoverage = [ordered]@{
    'scope_or_evidence' = '阅读范围|证据范围|证据边界|认识边界|版本与标题'
    'symbols_or_contract' = '符号|记号|输入与输出|输入张量|数据契约|输出 ABI|接口 ABI'
    'problem_definition' = '问题定义|问题形式化|任务定义|任务边界|解决什么问题|到底解决什么|输入输出'
    'method_or_dataflow' = '完整系统|完整流程|完整执行链|完整调用链|端到端调用链|系统总链|全链路|调用链|数据流|运行时数据流|网络结构|系统架构|算法流程|核心网络|关键设计|三阶段优化|Dynamic .*graph'
    'equations_or_objectives' = '公式|目标函数|优化目标|损失|重投影目标|束调整|三角化'
    'training_and_data' = '训练数据|训练目标|训练协议|训练 sample|训练 avatar|avatar learning|Training clip|数据集|数据构造|合成数据训练'
    'evaluation_protocol' = '评估协议|评测协议|量化协议|评价指标|定量结果|实验协议|实验|指标表|基准|Benchmark'
    'ablation' = '消融|Ablation'
    'failure_boundary' = '失败模式|主要局限|局限|限制|风险|外推边界'
    'motionflow_mapping' = 'MotionFlow'
    'knowledge_graph' = '知识图谱关系|图谱关系|语义关系|关系表'
}

$allMarkdown = Get-ChildItem -LiteralPath $VaultRoot -Filter '*.md' -Recurse -File
$knownTargets = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
foreach ($file in $allMarkdown) {
    [void]$knownTargets.Add($file.BaseName)
    $relative = [IO.Path]::GetRelativePath($VaultRoot, $file.FullName) -replace '\\', '/'
    [void]$knownTargets.Add(($relative -replace '\.md$', ''))
}

$results = @()
foreach ($entry in $noteMap.GetEnumerator()) {
    $key = $entry.Key
    $path = Join-Path $VaultRoot $entry.Value
    if (-not (Test-Path -LiteralPath $path)) {
        $results += [pscustomobject]@{ key=$key; path=$path; exists=$false; pass=$false; errors=@('missing note') }
        continue
    }

    $file = Get-Item -LiteralPath $path
    $text = Get-Content -LiteralPath $path -Raw -Encoding UTF8
    $lines = @($text -split "`r?`n")
    $pageCount = [int]$itemsByKey[$key].pdfs[0].pages
    $minimumBytes = if ($pageCount -gt 12) { 35000 } else { 25000 }
    $minimumLines = if ($pageCount -gt 12) { 550 } else { 400 }

    $errors = [System.Collections.Generic.List[string]]::new()
    if ($file.Length -lt $minimumBytes) { $errors.Add("bytes $($file.Length) < $minimumBytes") }
    if ($lines.Count -lt $minimumLines) { $errors.Add("lines $($lines.Count) < $minimumLines") }

    $frontmatterOk = $false
    if ($lines.Count -ge 3 -and $lines[0].Trim() -eq '---') {
        $closing = -1
        for ($i = 1; $i -lt [Math]::Min($lines.Count, 100); $i++) {
            if ($lines[$i].Trim() -eq '---') { $closing = $i; break }
        }
        $frontmatterOk = $closing -gt 0
    }
    if (-not $frontmatterOk) { $errors.Add('invalid or missing YAML frontmatter') }
    if ($text -notmatch "(?m)^zotero_key:\s*$([regex]::Escape($key))\s*$") {
        $errors.Add("missing or mismatched zotero_key: $key")
    }

    $pdfPath = [string]$itemsByKey[$key].pdfs[0].resolvedPath
    $pdfExists = Test-Path -LiteralPath $pdfPath
    $pdfHashOk = $null
    if (-not $pdfExists) {
        $errors.Add("missing source PDF: $pdfPath")
    } elseif ($VerifyPdfHash) {
        $actualHash = (Get-FileHash -LiteralPath $pdfPath -Algorithm SHA256).Hash.ToLowerInvariant()
        $expectedHash = ([string]$itemsByKey[$key].pdfs[0].sha256).ToLowerInvariant()
        $pdfHashOk = $actualHash -eq $expectedHash
        if (-not $pdfHashOk) { $errors.Add("source PDF SHA256 mismatch") }
    }

    $fenceCount = ([regex]::Matches($text, '(?m)^\s*```')).Count
    if (($fenceCount % 2) -ne 0) { $errors.Add("odd code-fence count: $fenceCount") }
    $mathFenceCount = ([regex]::Matches($text, '(?m)^\s*\$\$\s*$')).Count
    if (($mathFenceCount % 2) -ne 0) { $errors.Add("odd display-math fence count: $mathFenceCount") }
    if ($text.Contains([char]0xFFFD)) { $errors.Add('contains Unicode replacement character') }
    $brokenLinks = [System.Collections.Generic.List[string]]::new()
    foreach ($match in [regex]::Matches($text, '\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]')) {
        $target = $match.Groups[1].Value.Trim() -replace '\\', '/'
        $target = $target -replace '\.md$', ''
        if (-not $knownTargets.Contains($target) -and -not $knownTargets.Contains([IO.Path]::GetFileName($target))) {
            if (-not $brokenLinks.Contains($target)) { $brokenLinks.Add($target) }
        }
    }
    if ($brokenLinks.Count -gt 0) { $errors.Add("unresolved wikilinks: $($brokenLinks -join ', ')") }

    $nonBlank = $lines | Where-Object { $_.Trim().Length -ge 24 -and -not $_.Trim().StartsWith('|') }
    $repeatGroups = @($nonBlank | Group-Object | Where-Object Count -gt 3)
    if ($repeatGroups.Count -gt 0) { $errors.Add("suspicious repeated long lines: $($repeatGroups.Count) groups") }

    $missingCoverage = [System.Collections.Generic.List[string]]::new()
    foreach ($coverage in $requiredCoverage.GetEnumerator()) {
        if ($text -notmatch $coverage.Value) { $missingCoverage.Add($coverage.Key) }
    }
    if ($missingCoverage.Count -gt 0) { $errors.Add("missing depth coverage: $($missingCoverage -join ', ')") }

    $results += [pscustomobject]@{
        key = $key
        title = $file.BaseName
        path = $path
        exists = $true
        pdfPages = $pageCount
        pdfPath = $pdfPath
        pdfExists = $pdfExists
        pdfHashOk = $pdfHashOk
        bytes = $file.Length
        lines = $lines.Count
        minimumBytes = $minimumBytes
        minimumLines = $minimumLines
        headings = ([regex]::Matches($text, '(?m)^#{1,6}\s+')).Count
        displayMathBlocks = [int]($mathFenceCount / 2)
        markdownTables = ([regex]::Matches($text, '(?m)^\s*\|(?:\s*:?-+:?\s*\|)+\s*$')).Count
        wikilinks = ([regex]::Matches($text, '\[\[')).Count
        brokenLinks = @($brokenLinks)
        missingCoverage = @($missingCoverage)
        pass = ($errors.Count -eq 0)
        errors = @($errors)
    }
}

$summary = [pscustomobject]@{
    generatedAt = (Get-Date).ToString('o')
    noteCount = $results.Count
    passCount = @($results | Where-Object pass).Count
    failCount = @($results | Where-Object { -not $_.pass }).Count
    results = $results
}
$summary | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $JsonOut -Encoding UTF8
$results | Select-Object key,pdfPages,bytes,lines,headings,displayMathBlocks,markdownTables,wikilinks,pass | Format-Table -AutoSize
Write-Host "Audit JSON: $JsonOut"
if ($summary.failCount -gt 0) { exit 1 }
