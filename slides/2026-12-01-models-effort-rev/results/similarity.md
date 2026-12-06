<div class="eyebrow">RESULTS · SIMILARITY TO THE HANDWRITTEN REFERENCE</div>


<RunStrips :sources="{ 'models-effort': '/models-effort-runs.csv', tests: '/tests-configuration-runs.csv' }" initial-measure="embedding_distance" :measures="['embedding_distance', 'reference_diff_similarity_pct', 'diff_lines_changed']" one-direction />

<div class="source">models × effort: 1,010 ports · 8 models × 5 efforts, 12 per cell and direction (Haiku very high py→ts: 11) · Fable 5.2: 1–2 per cell · GLM 5.3 Flash: low, high, max, 5–7 per cell · tests: 8 test conditions, Opus medium, 12 per cell and direction · <code>measure-code-distance git-diff</code> · <code>measure-embedding</code><span class="date">2026-12-05</span></div>

<!--
- These measurements are not (yet) normalized
- Tests - more tests provide ports that are closer to the reference implementation
- Fable produced a more similar port in Python → TypeScript. Not in TypeScript → Python, where Haiku is closest and Fable second-farthest.
-->
