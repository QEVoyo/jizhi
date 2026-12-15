<template>
  <div class="sq" :class="{ compact }">
    <div class="sq-head">
      <span class="sq-type">{{ typeLabel }}</span>
      <span v-if="topic" class="sq-topic">{{ topic }}</span>
      <span v-if="difficulty" class="sq-diff">难度 {{ difficulty }}</span>
    </div>

    <p class="sq-stem">{{ stem }}</p>

    <div v-if="options.length" class="sq-options">
      <button
        v-for="o in options"
        :key="o.letter"
        class="sq-option"
        :class="optionClass(o.letter)"
        :disabled="revealed"
        @click="choose(o.letter)"
      >
        <b>{{ o.letter }}</b>
        <span>{{ o.text }}</span>
      </button>
    </div>

    <div v-else class="sq-free">
      <textarea
        v-model="freeAnswer"
        :disabled="revealed"
        rows="3"
        placeholder="写下你的答案"
      ></textarea>
    </div>

    <div class="sq-actions">
      <button v-if="!revealed" class="sq-reveal" @click="revealed = true">
        查看答案
      </button>
      <span v-else class="sq-verdict" :class="verdictClass">{{ verdictText }}</span>
      <span class="sq-hint">{{ revealed ? '答案已展开' : '先想一想，再展开答案' }}</span>
    </div>

    <div v-if="revealed" class="sq-answer">
      <p><b>正确答案：</b>{{ answerText }}</p>
      <p v-if="explanation"><b>解析：</b>{{ explanation }}</p>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  question: { type: Object, required: true },
  compact: { type: Boolean, default: false },
})

const revealed = ref(false)
const selected = ref([])
const freeAnswer = ref('')

const TYPE_LABELS = {
  choice: '单选题',
  choice_multi: '多选题',
  fill: '填空题',
  judge: '判断题',
  cloze: '完形填空',
  translation: '翻译题',
  essay: '写作题',
  programming: '编程题',
  listening_choice: '听力选择',
  listening_fill: '听力填空',
}

const typeLabel = computed(
  () => TYPE_LABELS[props.question.question_type] || props.question.question_type || '题目',
)
const topic = computed(
  () => props.question.topic || props.question.normalized_topic || props.question.category || '',
)
const difficulty = computed(() => {
  const n = Number(props.question.difficulty_score)
  return Number.isFinite(n) && n > 0 ? Math.round(n) : 0
})

function parsedContent() {
  let raw = props.question.content
  if (typeof raw === 'string') {
    const text = raw.trim()
    if (text.startsWith('{')) {
      try {
        raw = JSON.parse(text)
      } catch {
        raw = null
      }
    }
  }
  return raw && typeof raw === 'object' ? raw : {}
}

const stem = computed(() => {
  const raw = parsedContent()
  return (
    raw.stem ||
    props.question.title ||
    props.question.question_content ||
    '（题干为空）'
  )
})

const options = computed(() => {
  const raw = parsedContent()
  let list = raw.options
  if (!list) list = props.question.options
  if (Array.isArray(list)) {
    return list.map((item, index) => {
      const text = String(item ?? '')
      const m = text.match(/^\s*([A-Za-z])[.、:：)]\s*(.*)$/)
      return {
        letter: m ? m[1].toUpperCase() : String.fromCharCode(65 + index),
        text: m ? m[2] : text,
      }
    })
  }
  if (list && typeof list === 'object') {
    return Object.entries(list).map(([key, value], index) => ({
      letter: /^[A-Za-z]$/.test(key) ? key.toUpperCase() : String.fromCharCode(65 + index),
      text: String(value ?? ''),
    }))
  }
  return []
})

const answerLetters = computed(() => {
  const raw = props.question.answer
  const text = Array.isArray(raw) ? raw.join(',') : String(raw ?? '')
  const letters = (text.toUpperCase().match(/[A-Z]/g) || []).filter(l =>
    options.value.some(o => o.letter === l),
  )
  return [...new Set(letters)]
})

const isMulti = computed(
  () => props.question.question_type === 'choice_multi' || answerLetters.value.length > 1,
)

const answerText = computed(() => {
  if (answerLetters.value.length) {
    return answerLetters.value
      .map(letter => {
        const opt = options.value.find(o => o.letter === letter)
        return opt ? `${letter}. ${opt.text}` : letter
      })
      .join('；')
  }
  const raw = props.question.answer
  const text = Array.isArray(raw) ? raw.join('；') : String(raw ?? '').trim()
  return text || '（未提供）'
})

const explanation = computed(() => String(props.question.explanation || '').trim())

const isCorrect = computed(() => {
  if (!answerLetters.value.length || !selected.value.length) return null
  const sel = [...selected.value].sort().join('')
  const ans = [...answerLetters.value].sort().join('')
  return sel === ans
})

const verdictText = computed(() => {
  if (isCorrect.value === null) return '答案已展开'
  return isCorrect.value ? '回答正确' : '回答错误'
})

const verdictClass = computed(() => {
  if (isCorrect.value === null) return 'neutral'
  return isCorrect.value ? 'correct' : 'wrong'
})

function choose(letter) {
  if (revealed.value) return
  if (isMulti.value) {
    const next = new Set(selected.value)
    next.has(letter) ? next.delete(letter) : next.add(letter)
    selected.value = [...next]
    return
  }
  selected.value = [letter]
  revealed.value = true
}

function optionClass(letter) {
  if (!revealed.value) {
    return selected.value.includes(letter) ? 'picked' : ''
  }
  const correct = answerLetters.value.includes(letter)
  const picked = selected.value.includes(letter)
  if (correct) return 'correct'
  if (picked) return 'wrong'
  return 'muted'
}
</script>

<style scoped>
.sq {
  --q-text: var(--s-text, #eef3ff);
  --q-text2: var(--s-text2, #c3cde6);
  --q-text3: var(--s-text3, #8c98b8);
  --q-brand: var(--s-brand, #8ab4ff);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 22px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.035));
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 24px 60px rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(26px) saturate(1.35);
  -webkit-backdrop-filter: blur(26px) saturate(1.35);
  padding: 18px;
  color: var(--q-text);
  transition: transform 0.22s ease, box-shadow 0.22s ease;
}
.sq:hover {
  transform: translateY(-1px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 30px 70px rgba(0, 0, 0, 0.34);
}
.sq.compact {
  padding: 15px;
  border-radius: 17px;
  background: rgba(255, 255, 255, 0.045);
  border-color: rgba(255, 255, 255, 0.08);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(18px) saturate(1.2);
  -webkit-backdrop-filter: blur(18px) saturate(1.2);
}
.sq.compact:hover {
  transform: none;
}
.sq-head {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 11px;
}
.sq-type {
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.4px;
  color: #b9d2ff;
  background: rgba(138, 180, 255, 0.12);
  border: 1px solid rgba(138, 180, 255, 0.22);
  padding: 3px 9px;
  border-radius: 999px;
}
.sq-topic,
.sq-diff {
  font-size: 11px;
  color: var(--q-text3);
}
.sq-stem {
  margin: 0 0 13px;
  font-size: 15.5px;
  line-height: 1.78;
  color: #f2f6ff;
  white-space: pre-wrap;
  text-shadow: 0 6px 24px rgba(59, 130, 246, 0.1);
}
.sq.compact .sq-stem {
  font-size: 14.5px;
}
.sq-options {
  display: grid;
  gap: 9px;
}
.sq-option {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  width: 100%;
  text-align: left;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 13px;
  background: rgba(255, 255, 255, 0.045);
  padding: 11px 13px;
  font-size: 14px;
  line-height: 1.55;
  color: var(--q-text);
  cursor: pointer;
  transition: border-color 0.18s, background 0.18s, box-shadow 0.18s, transform 0.18s;
}
.sq-option:hover:not(:disabled) {
  border-color: rgba(138, 180, 255, 0.55);
  background: rgba(138, 180, 255, 0.1);
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.08);
  transform: translateY(-1px);
}
.sq-option:disabled {
  cursor: default;
}
.sq-option b {
  flex: none;
  width: 20px;
  color: var(--q-brand);
  font-weight: 800;
}
.sq-option.picked {
  border-color: rgba(138, 180, 255, 0.62);
  background: rgba(138, 180, 255, 0.14);
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}
.sq-option.correct {
  border-color: rgba(74, 222, 128, 0.55);
  background: rgba(74, 222, 128, 0.12);
  box-shadow: 0 0 0 3px rgba(74, 222, 128, 0.08);
}
.sq-option.wrong {
  border-color: rgba(248, 113, 113, 0.55);
  background: rgba(248, 113, 113, 0.12);
  box-shadow: 0 0 0 3px rgba(248, 113, 113, 0.08);
}
.sq-option.muted {
  opacity: 0.62;
}
.sq-free textarea {
  width: 100%;
  box-sizing: border-box;
  resize: vertical;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 13px;
  padding: 11px 13px;
  font: inherit;
  font-size: 14px;
  line-height: 1.6;
  color: var(--q-text);
  background: rgba(255, 255, 255, 0.05);
  outline: none;
  transition: border-color 0.18s, box-shadow 0.18s;
}
.sq-free textarea:focus {
  border-color: rgba(138, 180, 255, 0.6);
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1);
}
.sq-free textarea::placeholder {
  color: var(--q-text3);
}
.sq-actions {
  display: flex;
  align-items: center;
  gap: 11px;
  flex-wrap: wrap;
  margin-top: 13px;
}
.sq-reveal {
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 11px;
  background: linear-gradient(135deg, #4f8dff, #3b82f6 52%, #6366f1);
  color: #fff;
  font-size: 13px;
  font-weight: 700;
  padding: 10px 18px;
  cursor: pointer;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28), 0 10px 26px rgba(59, 130, 246, 0.32);
  transition: transform 0.18s, filter 0.18s;
}
.sq-reveal:hover {
  transform: translateY(-1px);
  filter: brightness(1.06);
}
.sq-verdict {
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.3px;
}
.sq-verdict.correct {
  color: #6ee7a0;
  text-shadow: 0 0 20px rgba(74, 222, 128, 0.25);
}
.sq-verdict.wrong {
  color: #ff9d9d;
  text-shadow: 0 0 20px rgba(248, 113, 113, 0.22);
}
.sq-verdict.neutral {
  color: var(--q-text3);
}
.sq-hint {
  font-size: 11px;
  color: var(--q-text3);
}
.sq-answer {
  margin-top: 13px;
  padding-top: 12px;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  font-size: 13.5px;
  line-height: 1.78;
  color: var(--q-text2);
}
.sq-answer p {
  margin: 0 0 7px;
}
.sq-answer p:last-child {
  margin-bottom: 0;
}
.sq-answer b {
  color: var(--q-text);
}


/* ===== 弹性布局：题目卡随容器伸缩 ===== */
.sq,
.sq *,
.sq *::before,
.sq *::after {
  box-sizing: border-box;
}
.sq {
  width: 100%;
  min-width: 0;
}
.sq-stem,
.sq-answer,
.sq-option span {
  overflow-wrap: anywhere;
}
.sq-option {
  min-height: 46px;
}
.sq-option span {
  min-width: 0;
}
.sq-reveal {
  min-height: 40px;
}
@media (max-width: 420px) {
  .sq {
    padding: 14px;
    border-radius: 18px;
  }
  .sq.compact {
    padding: 12px;
  }
  .sq-actions {
    gap: 8px;
  }
}


/* 弹性动效 */
.sq-option,
.sq-reveal {
  transition-timing-function: cubic-bezier(0.22, 1.1, 0.36, 1);
}
.sq-option:active:not(:disabled) {
  transform: scale(0.99);
}
.sq-reveal:active {
  transform: translateY(0) scale(0.97);
}

</style>
