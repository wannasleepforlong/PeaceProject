<template>
  <div class="home-container">
    <nav class="navbar">
      <div class="nav-brand">MIROFISH</div>
      <div class="nav-links">
        <button class="lang-toggle" @click="toggleLang">
          {{ locale === 'en' ? '中文' : 'EN' }}
        </button>
        <a href="https://github.com/666ghj/MiroFish" target="_blank" class="github-link">
          {{ t('nav.github') }}
        </a>
      </div>
    </nav>

    <main class="main-content">
      <section class="hero-section">
        <div class="hero-copy">
          <div class="tag-row">
            <span class="tag">{{ t('home.tagline') }}</span>
            <span class="version">{{ t('home.version') }}</span>
          </div>
          <h1 class="title">
            {{ t('home.title1') }}<br>
            <span>{{ t('home.title2') }}</span>
          </h1>
          <p class="hero-desc">{{ t('home.readyDesc') }}</p>
        </div>
        <img src="../assets/logo/MiroFish_logo_left.jpeg" alt="MiroFish Logo" class="hero-logo" />
      </section>

      <section class="dashboard-section">
        <div class="left-panel">
          <div class="panel-header">{{ t('home.workflowSeq') }}</div>
          <div class="workflow-list">
            <div class="workflow-item">
              <span class="step-num">01</span>
              <div>
                <div class="step-title">{{ t('home.step1Title') }}</div>
                <div class="step-desc">{{ t('home.step1Desc') }}</div>
              </div>
            </div>
            <div class="workflow-item">
              <span class="step-num">02</span>
              <div>
                <div class="step-title">{{ t('home.step2Title') }}</div>
                <div class="step-desc">{{ t('home.step2Desc') }}</div>
              </div>
            </div>
            <div class="workflow-item">
              <span class="step-num">03</span>
              <div>
                <div class="step-title">{{ t('home.step3Title') }}</div>
                <div class="step-desc">{{ t('home.step3Desc') }}</div>
              </div>
            </div>
            <div class="workflow-item">
              <span class="step-num">04</span>
              <div>
                <div class="step-title">{{ t('home.step4Title') }}</div>
                <div class="step-desc">{{ t('home.step4Desc') }}</div>
              </div>
            </div>
            <div class="workflow-item">
              <span class="step-num">05</span>
              <div>
                <div class="step-title">{{ t('home.step5Title') }}</div>
                <div class="step-desc">{{ t('home.step5Desc') }}</div>
              </div>
            </div>
          </div>
        </div>

        <div class="right-panel">
          <div class="console-box">
            <div class="console-section">
              <div class="console-header">
                <span class="console-label">{{ t('home.seedLabel') }}</span>
                <span class="console-meta">{{ t('home.seedFormats') }}</span>
              </div>

              <div class="country-grid">
                <label class="country-field">
                  <span class="country-label">{{ t('home.country1Label') }}</span>
                  <select v-model="formData.country1" class="country-select" :disabled="loading">
                    <option value="">{{ t('home.selectCountry') }}</option>
                    <option v-for="country in countries" :key="`a-${country}`" :value="country">
                      {{ country }}
                    </option>
                  </select>
                </label>

                <label class="country-field">
                  <span class="country-label">{{ t('home.country2Label') }}</span>
                  <select v-model="formData.country2" class="country-select" :disabled="loading">
                    <option value="">{{ t('home.selectCountry') }}</option>
                    <option v-for="country in countries" :key="`b-${country}`" :value="country">
                      {{ country }}
                    </option>
                  </select>
                </label>
              </div>

              <p v-if="sameCountrySelected" class="field-warning">{{ t('home.countryMismatch') }}</p>
            </div>

            <div class="console-section">
              <div class="console-header">
                <span class="console-label">{{ t('home.newsParamsLabel') }}</span>
                <span class="console-meta">{{ t('home.newsParamsMeta') }}</span>
              </div>

              <div class="news-settings">
                <label class="toggle-row">
                  <input v-model="formData.enableLiveNews" type="checkbox" />
                  <span>{{ t('home.enableLiveNews') }}</span>
                </label>

                <label class="limit-field">
                  <span class="country-label">{{ t('home.liveNewsLimitLabel') }}</span>
                  <input v-model.number="formData.liveNewsLimit" type="number" min="1" max="20" class="limit-input" :disabled="!formData.enableLiveNews || loading" />
                </label>

                <label class="toggle-row">
                  <input v-model="formData.enableHistoricalNews" type="checkbox" />
                  <span>{{ t('home.enableHistoricalNews') }}</span>
                </label>

                <label class="limit-field">
                  <span class="country-label">{{ t('home.historicalNewsLimitLabel') }}</span>
                  <input v-model.number="formData.historicalNewsLimit" type="number" min="1" max="20" class="limit-input" :disabled="!formData.enableHistoricalNews || loading" />
                </label>
              </div>
            </div>

            <div class="console-divider">
              <span>{{ t('home.inputParams') }}</span>
            </div>

            <div class="console-section">
              <div class="console-header">
                <span class="console-label">{{ t('home.promptLabel') }}</span>
              </div>
              <div class="input-wrapper">
                <textarea
                  v-model="formData.simulationRequirement"
                  class="code-input"
                  :placeholder="t('home.promptPlaceholder')"
                  rows="6"
                  :disabled="loading"
                ></textarea>
                <div class="model-badge">{{ t('home.engineBadge') }}</div>
              </div>
            </div>

            <div class="console-section btn-section">
              <button class="start-engine-btn" @click="startSimulation" :disabled="!canSubmit || loading">
                <span v-if="!loading">{{ t('home.startEngine') }}</span>
                <span v-else>{{ t('home.initializing') }}</span>
                <span class="btn-arrow">→</span>
              </button>
            </div>
          </div>
        </div>
      </section>

      <HistoryDatabase />
    </main>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import HistoryDatabase from '../components/HistoryDatabase.vue'

const router = useRouter()
const { t, locale } = useI18n()

const countries = [
  'China',
  'India',
  'Iran',
  'Israel',
  'Pakistan',
  'Russia',
  'Ukraine',
  'United Kingdom',
  'United States'
]

const formData = ref({
  country1: '',
  country2: '',
  simulationRequirement: '',
  enableLiveNews: true,
  enableHistoricalNews: false,
  liveNewsLimit: 5,
  historicalNewsLimit: 5
})

const loading = ref(false)

const toggleLang = () => {
  locale.value = locale.value === 'en' ? 'zh' : 'en'
  localStorage.setItem('locale', locale.value)
}

const sameCountrySelected = computed(() => {
  return formData.value.country1 && formData.value.country1 === formData.value.country2
})

const canSubmit = computed(() => {
  return (
    formData.value.country1.trim() !== '' &&
    formData.value.country2.trim() !== '' &&
    !sameCountrySelected.value &&
    formData.value.simulationRequirement.trim() !== ''
  )
})

const startSimulation = () => {
  if (!canSubmit.value || loading.value) return

  const liveNewsLimit = Math.min(20, Math.max(1, Number(formData.value.liveNewsLimit) || 5))
  const historicalNewsLimit = Math.min(20, Math.max(1, Number(formData.value.historicalNewsLimit) || 5))

  import('../store/pendingUpload.js').then(({ setPendingUpload }) => {
    setPendingUpload({
      country1: formData.value.country1,
      country2: formData.value.country2,
      simulationRequirement: formData.value.simulationRequirement,
      enableLiveNews: formData.value.enableLiveNews,
      enableHistoricalNews: formData.value.enableHistoricalNews,
      liveNewsLimit,
      historicalNewsLimit
    })

    router.push({
      name: 'Process',
      params: { projectId: 'new' }
    })
  })
}
</script>

<style scoped>
:root {
  --black: #000;
  --white: #fff;
  --orange: #ff5a36;
  --border: #e7e7e7;
  --muted: #6b7280;
  --bg: #f8f8f8;
  --font-mono: 'JetBrains Mono', monospace;
  --font-sans: 'Space Grotesk', 'Noto Sans SC', system-ui, sans-serif;
}

.home-container {
  min-height: 100vh;
  background: var(--white);
  color: var(--black);
  font-family: var(--font-sans);
}

.navbar {
  height: 60px;
  background: var(--black);
  color: var(--white);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 32px;
}

.nav-brand,
.github-link,
.lang-toggle,
.console-label,
.console-meta,
.panel-header,
.step-num,
.model-badge {
  font-family: var(--font-mono);
}

.nav-links {
  display: flex;
  align-items: center;
  gap: 12px;
}

.lang-toggle {
  background: transparent;
  border: 1px solid #333;
  color: var(--white);
  padding: 6px 12px;
  cursor: pointer;
}

.github-link {
  color: var(--white);
  text-decoration: none;
}

.main-content {
  max-width: 1360px;
  margin: 0 auto;
  padding: 48px 32px 64px;
}

.hero-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 32px;
  margin-bottom: 56px;
}

.tag-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.tag {
  background: var(--orange);
  color: var(--white);
  padding: 4px 10px;
  font-size: 12px;
}

.version {
  color: #8a8a8a;
  font-size: 12px;
}

.title {
  margin: 0 0 16px;
  font-size: clamp(2.6rem, 5vw, 4.4rem);
  line-height: 1.05;
  letter-spacing: -0.04em;
}

.title span {
  color: var(--orange);
}

.hero-desc {
  max-width: 620px;
  color: var(--muted);
  line-height: 1.7;
}

.hero-logo {
  width: min(100%, 420px);
}

.dashboard-section {
  display: grid;
  grid-template-columns: minmax(280px, 0.9fr) minmax(380px, 1.1fr);
  gap: 32px;
  align-items: start;
}

.left-panel,
.console-box {
  border: 1px solid var(--border);
  background: var(--white);
}

.left-panel {
  padding: 24px;
}

.panel-header {
  font-size: 12px;
  color: #8a8a8a;
  margin-bottom: 20px;
}

.workflow-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.workflow-item {
  display: flex;
  gap: 16px;
}

.step-num {
  color: #b7b7b7;
  font-weight: 700;
}

.step-title {
  font-weight: 600;
  margin-bottom: 4px;
}

.step-desc {
  color: var(--muted);
  font-size: 14px;
  line-height: 1.5;
}

.console-box {
  padding: 8px;
}

.console-section {
  padding: 20px;
}

.console-header {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  font-size: 12px;
  color: #6a6a6a;
}

.country-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.country-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.country-label {
  font-size: 12px;
  color: var(--muted);
}

.country-select,
.code-input {
  width: 100%;
  border: 1px solid #dcdcdc;
  background: var(--bg);
  padding: 14px 16px;
  font: inherit;
  outline: none;
}

.country-select:focus,
.code-input:focus {
  border-color: var(--orange);
  background: var(--white);
}

.field-warning {
  margin: 12px 0 0;
  color: #c53030;
  font-size: 13px;
}

.news-settings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.toggle-row,
.limit-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.toggle-row {
  justify-content: center;
  padding: 14px 16px;
  border: 1px solid #dcdcdc;
  background: var(--bg);
  font-size: 14px;
}

.toggle-row input {
  margin-right: 8px;
}

.limit-input {
  width: 100%;
  border: 1px solid #dcdcdc;
  background: var(--bg);
  padding: 14px 16px;
  font: inherit;
  outline: none;
}

.limit-input:focus {
  border-color: var(--orange);
  background: var(--white);
}

.console-divider {
  display: flex;
  align-items: center;
  margin: 4px 0;
}

.console-divider::before,
.console-divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--border);
}

.console-divider span {
  padding: 0 12px;
  color: #a0a0a0;
  font-family: var(--font-mono);
  font-size: 11px;
}

.input-wrapper {
  position: relative;
}

.code-input {
  min-height: 170px;
  resize: vertical;
  font-family: var(--font-mono);
  line-height: 1.6;
}

.model-badge {
  position: absolute;
  right: 14px;
  bottom: 12px;
  font-size: 11px;
  color: #9a9a9a;
}

.btn-section {
  padding-top: 0;
}

.start-engine-btn {
  width: 100%;
  border: none;
  background: var(--black);
  color: var(--white);
  padding: 18px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 16px;
  cursor: pointer;
  transition: background 0.2s ease, transform 0.2s ease;
}

.start-engine-btn:hover:not(:disabled) {
  background: var(--orange);
  transform: translateY(-1px);
}

.start-engine-btn:disabled {
  background: #d8d8d8;
  color: #8b8b8b;
  cursor: not-allowed;
}

@media (max-width: 980px) {
  .hero-section,
  .dashboard-section {
    grid-template-columns: 1fr;
    display: grid;
  }

  .hero-logo {
    justify-self: start;
    width: min(100%, 320px);
  }
}

@media (max-width: 640px) {
  .navbar,
  .main-content {
    padding-left: 20px;
    padding-right: 20px;
  }

  .country-grid {
    grid-template-columns: 1fr;
  }

  .news-settings {
    grid-template-columns: 1fr;
  }
}
</style>
