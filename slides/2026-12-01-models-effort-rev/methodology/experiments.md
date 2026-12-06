<div class="eyebrow">METHODOLOGY · THREE EXPERIMENTS</div>

# Which model, effort and tests give a port that works, and at what cost?

<div class="explain">Three experiments, one library, both directions. Each port: one agent, one sandbox, the reference read-only, no network.</div>

<div class="big-steps">
  <div><strong>V1 · pilot</strong><span>Opus 5, high effort. Vary which tests the agent sees. Found the <code>__pycache__</code> leak.</span><em>4 conditions × 2 directions · <b>42 ports</b> · $286</em></div>
  <div><strong>V2 · models × effort</strong><span>Fable 5.1, Opus, Sonnet, Haiku, GPT Astra, Sol, Terra, Luna × low, medium, high, very high, max. Plus Fable 5.2 and GLM 5.3 Flash, partial. Unit and source tests always on.</span><em>40 cells × 2 directions × 12 runs, plus 51 partial · <b>1,010 ports</b> · $3,804</em></div>
  <div><strong>V2 · tests</strong><span>Opus 5.5, medium effort. Every combination of unit, source and target tests on or off.</span><em>8 conditions × 2 directions × 12 runs · <b>192 ports</b> · $355</em></div>
</div>

<div class="source">source = language-agnostic integration tests in the source language, target = the same tests in the target language · $ = every API call in the transcripts at list rates (Claude and OpenAI; GLM at the OpenRouter provider median; V1: Claude Code's own figure) · Fable 5.2: 1–2 runs per cell · GLM: low, high, max, 5–7 per cell · 2026-09 to 2026-12</div>
