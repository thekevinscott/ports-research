<script setup>
import { computed, ref } from 'vue'

const props = defineProps({ src: { type: String, required: true }, open: { type: String, default: '' }, all: { type: String, required: true } })
const emit = defineEmits(['open'])
const questions = ref([])
fetch(props.src).then(response => response.json()).then(data => { questions.value = data.map(q => ({ ...q, heading: q.question ?? q.title, when: q.asked ?? q.date, lead: q.answer ?? q.summary })) })
const current = computed(() => questions.value.find(q => q.id === props.open))
</script>

<template>
  <section v-if="!current" class="index">
    <ol>
      <li v-for="q in questions" :key="q.id">
        <a href="#" @click.prevent="emit('open', q.id)">{{ q.heading }}</a>
        <span class="asked">{{ q.when }}</span>
        <p>{{ q.lead }}</p>
      </li>
    </ol>
  </section>
  <section v-else class="drilldown">
    <a href="#" class="back" @click.prevent="emit('open', '')">← {{ all }}</a>
    <h2>{{ current.heading }}</h2>
    <p class="answer">{{ current.lead }}</p>
    <ul class="findings"><li v-for="finding in current.findings" :key="finding">{{ finding }}</li></ul>
    <div v-for="table in current.tables" :key="table.title" class="table">
      <h3>{{ table.title }}</h3>
      <table>
        <thead><tr><th v-for="column in table.columns" :key="column">{{ column }}</th></tr></thead>
        <tbody><tr v-for="(row, index) in table.rows" :key="index"><td v-for="(cell, c) in row" :key="c">{{ cell }}</td></tr></tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.index ol { padding-left: 20px; }
.index li { margin-bottom: 18px; }
.index a { font-size: 16px; font-weight: 700; color: var(--ink); }
.index p { margin: 4px 0 0; color: #415369; font-size: 14px; }
.asked { margin-left: 8px; font-size: 12px; color: #8492a3; }
.back { font-size: 13px; color: #415369; }
h2 { font-size: 20px; margin: 12px 0; }
.answer { font-size: 15px; font-weight: 600; margin: 0 0 14px; }
h3 { font-size: 14px; margin: 24px 0 6px; }
.findings li { margin-bottom: 6px; font-size: 14px; line-height: 1.45; }
.table { overflow-x: auto; }
table { border-collapse: collapse; font-size: 12px; }
th, td { border-bottom: 1px solid #e3e8ed; padding: 4px 10px 4px 0; text-align: left; vertical-align: top; }
th { color: #415369; }
</style>
