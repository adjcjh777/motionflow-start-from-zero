# GVHMR-level paper note acceptance spec

Reference note: `F:\Obsidian-vault\RL\RL\多目视频动作提取\GVHMR原理、实现与多目视频动作提取扩展.md` (about 72 KB / 2100 lines).

## Depth, not padding

- Target at least 25 KB / 400 lines for a short 8-12 page paper.
- Target at least 35 KB / 550 lines for a paper with substantial appendix or more than 12 pages.
- Length alone does not pass; repeated prose, copied reference lists, or raw PDF dumps do not count.

## Required structure

1. YAML with stable `zotero_key`, aliases, cluster and evidence status.
2. One-sentence conclusion and explicit claim/source-audit/local-validation boundary.
3. Reading scope: paper version, venue, PDF pages, project/code/data links when available.
4. Symbol table before equations.
5. Problem formulation, assumptions, inputs and outputs.
6. Complete pipeline/call chain and tensor/record ABI.
7. Every central equation reproduced selectively, with:
   - plain-language intuition;
   - term-by-term dimensions/meaning;
   - optimization/training role;
   - failure or degeneracy conditions.
8. Architecture/module walkthrough in execution order.
9. Training/data construction, losses, schedules, hardware and dependencies.
10. Evaluation protocol: splits, GT/detector/calibration conditions, alignment, sample count and metrics.
11. Main tables transcribed selectively with units and comparison caveats.
12. Ablations and what each one actually proves.
13. Failure cases, limitations, licenses/open-source boundary and missing evidence.
14. MotionFlow mapping: concrete fields, transforms, gates, adapters and executable validation route.
15. Semantic wikilink relation table and open research questions.

## Non-negotiable boundaries

- Do not present author claims as local reproduction.
- Synchronized/GT-box/GT-calibration/synthetic results must retain those qualifiers.
- Simulation, policy training and real-robot proof are separate levels.
- Multi-shot is not synchronized multi-view; arbitrary camera is not asynchronous camera.
- Keep exact units, alignment protocol and sample counts with metrics.

## Validation

- Use `apply_patch` only for edits.
- No broken YAML, math/code fences, replacement characters or patch markers.
- Preserve and validate all existing wikilinks and the correct Zotero key.
