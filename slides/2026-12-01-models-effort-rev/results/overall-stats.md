<div class="eyebrow">RESULTS · OVERALL STATISTICS</div>

<RunStrips compact :sources="{ 'models-effort': '/models-effort-runs.csv', tests: '/tests-configuration-runs.csv' }" :measures="['wall_minutes', 'output_tokens', 'cost_usd', 'file_count', 'loc']" reference="/reference.json" />

<div class="source">models × effort: 1,010 ports · 8 models × 5 efforts, 12 per cell and direction (Haiku very high py→ts: 11) · Fable 5.2: 1–2 per cell · GLM 5.3 Flash: low, high, max, 5–7 per cell · tests: 8 test conditions, Opus medium, 12 per cell and direction · cost = transcript API calls at list rates, <code>scripts/cost_metrics.py</code> · Fable 5.2 ran on Claude Code 2.1.335, which also counts an estimate for responses cut off mid-stream; at most 82,985 tokens across the 5 runs that did not compact.<span class="date">2026-12-05</span></div>

<!--
- Wall time: effort matters
- Haiku uses more tokens but cost depends on models
- Files & LOC: all ports were smaller than the references
- Tests
  - Unit tests increased cost (2.5–3.3M tokens vs 0.8–1.6M). Likely because the port carried the unit tests too; not measured.
  - Integration tests were cheaper than no tests at all.
-->
