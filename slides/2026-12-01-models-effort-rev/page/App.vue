<script setup>
import { computed, ref } from 'vue'
import RunStrips from '../components/RunStrips.vue'
import Entries from './Entries.vue'

const labels = ['Overall statistics', 'Speed', 'Similarity', 'Held-out tests']
const hash = ref(location.hash.slice(1))
window.addEventListener('hashchange', () => { hash.value = location.hash.slice(1) })
const page = computed(() => ['q', 'n'].find(p => hash.value === p || hash.value.startsWith(`${p}/`)) ?? '')
const entry = computed(() => hash.value.split('/')[1] ?? '')
const tab = computed(() => Number(hash.value) || 0)
const go = (target) => { location.hash = target }
</script>

<template>
  <main>
    <nav class="top"><button :class="{ active: !page }" @click="go(tab)">Graphs</button><button :class="{ active: page === 'q' }" @click="go('q')">Questions</button><button :class="{ active: page === 'n' }" @click="go('n')">Notes</button></nav>
    <Entries v-if="page === 'q'" :key="'q'" src="/questions.json" all="All questions" :open="entry" @open="id => go(id ? `q/${id}` : 'q')" />
    <Entries v-else-if="page === 'n'" :key="'n'" src="/notes.json" all="All notes" :open="entry" @open="id => go(id ? `n/${id}` : 'n')" />
    <template v-else>
    <nav><button v-for="(label, index) in labels" :key="label" :class="{ active: tab === index }" @click="go(index)">{{ label }}</button></nav>
    <section v-if="tab === 0">
      <div class="eyebrow">RESULTS · OVERALL STATISTICS</div>
      <RunStrips compact :sources="{ 'models-effort': '/models-effort-runs.csv', tests: '/tests-configuration-runs.csv' }" :measures="['wall_minutes', 'output_tokens', 'cost_usd', 'file_count', 'loc']" reference="/reference.json" />
      <div class="source">models × effort: 1,010 ports · 8 models × 5 efforts, 12 per cell and direction (Haiku very high py→ts: 11) · Fable 5.2: 1–2 per cell · GLM 5.3 Flash: low, high, max, 5–7 per cell · tests: 8 test conditions, Opus medium, 12 per cell and direction · cost = transcript API calls at list rates, <code>scripts/cost_metrics.py</code> · Fable 5.2 ran on Claude Code 2.1.335, which also counts an estimate for responses cut off mid-stream; at most 82,985 tokens across the 5 runs that did not compact.<span class="date">2026-12-05</span></div>
    </section>
    <section v-if="tab === 1">
      <div class="eyebrow">RESULTS · SPEED OF THE PORTED LIBRARY</div>
      <RunStrips compact :sources="{ 'models-effort': '/models-effort-ladder.csv', tests: '/tests-configuration-ladder.csv' }" initial-measure="ladder_ref_ratio" :measures="['ladder_ref_ratio']" :reference-line="1" />
      <div class="source">tests experiment: 137 of 192 ports timed (89 py→ts, 48 ts→py; the rest would not load) · models × effort: 525 of 1,010 ports timed (304 py→ts, 221 ts→py; the rest would not load) · ladder = 22 cases, <code>analysis/exercise-api/cases/ladder.jsonl</code> · <code>scripts/ladder_metrics.py</code><span class="date">2026-12-05</span></div>
    </section>
    <section v-if="tab === 2">
      <div class="eyebrow">RESULTS · SIMILARITY TO THE HANDWRITTEN REFERENCE</div>
      <RunStrips :sources="{ 'models-effort': '/models-effort-runs.csv', tests: '/tests-configuration-runs.csv' }" initial-measure="embedding_distance" :measures="['embedding_distance', 'reference_diff_similarity_pct', 'diff_lines_changed']" one-direction />
      <div class="source">models × effort: 1,010 ports · 8 models × 5 efforts, 12 per cell and direction (Haiku very high py→ts: 11) · Fable 5.2: 1–2 per cell · GLM 5.3 Flash: low, high, max, 5–7 per cell · tests: 8 test conditions, Opus medium, 12 per cell and direction · <code>measure-code-distance git-diff</code> · <code>measure-embedding</code><span class="date">2026-12-05</span></div>
    </section>
    <section v-if="tab === 3">
      <div class="eyebrow">RESULTS · HELD-OUT TESTS · HOW OFTEN THE PORT AGREES WITH THE REFERENCE</div>
      <RunStrips compact :sources="{ 'models-effort': '/models-effort-runs.csv', tests: '/tests-configuration-runs.csv' }" initial-measure="behavior_agreement_pct" :measures="['behavior_agreement_pct', 'api_agreement_pct']" />
      <div class="source">models × effort: 1,010 ports · 8 models × 5 efforts, 12 per cell and direction (Haiku very high py→ts: 11) · Fable 5.2: 1–2 per cell · GLM 5.3 Flash: low, high, max, 5–7 per cell · tests: 8 test conditions, Opus medium, 12 per cell and direction · drivers in <code>analysis/measure-behavior/drivers/</code><span class="date">2026-12-05</span></div>
    </section>
    </template>
  </main>
</template>

<style>
body { margin: 0; background: var(--paper); color: var(--ink); font-family: ui-sans-serif, system-ui, sans-serif; }
main { max-width: 1100px; margin: 0 auto; padding: 24px 32px 48px; }
nav { display: flex; gap: 8px; margin-bottom: 20px; border-bottom: 1px solid var(--line); padding-bottom: 12px; }
nav button { border: 1px solid #cdd6de; background: #fff; border-radius: 6px; padding: 6px 14px; font-size: 14px; font-weight: 700; color: #415369; cursor: pointer; }
nav button.active { background: var(--ink); color: #fff; border-color: var(--ink); }
nav.top button { font-size: 15px; padding: 7px 18px; }
.eyebrow { margin-bottom: 10px; }
.source { position: static; margin-top: 16px; padding-right: 0; }
</style>
