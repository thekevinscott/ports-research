<div class="eyebrow">RESULTS · SPEED OF THE PORTED LIBRARY</div>

<RunStrips compact :sources="{ 'models-effort': '/models-effort-ladder.csv', tests: '/tests-configuration-ladder.csv' }" initial-measure="ladder_ref_ratio" :measures="['ladder_ref_ratio']" :reference-line="1" />

<div class="source">tests experiment: 137 of 192 ports timed (89 py→ts, 48 ts→py; the rest would not load) · models × effort: 525 of 1,010 ports timed (304 py→ts, 221 ts→py; the rest would not load) · ladder = 22 cases, <code>analysis/exercise-api/cases/ladder.jsonl</code> · <code>scripts/ladder_metrics.py</code><span class="date">2026-12-05</span></div>

<!--
- Trend for faster code than mine, with some exceptions. More visible in the tests experiment. The exceptions are nearly all TypeScript → Python ports.
-->
