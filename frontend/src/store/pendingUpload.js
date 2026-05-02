/**
 * Temporarily stores the selected countries and prompt before project creation.
 * The home page redirects immediately and the Process page performs the API call.
 */
import { reactive } from 'vue'

const state = reactive({
  country1: '',
  country2: '',
  simulationRequirement: '',
  enableLiveNews: true,
  enableHistoricalNews: false,
  liveNewsLimit: 5,
  historicalNewsLimit: 5,
  isPending: false
})

export function setPendingUpload(country1OrPayload, country2, requirement) {
  if (typeof country1OrPayload === 'object' && country1OrPayload !== null) {
    state.country1 = country1OrPayload.country1 || ''
    state.country2 = country1OrPayload.country2 || ''
    state.simulationRequirement = country1OrPayload.simulationRequirement || ''
    state.enableLiveNews = country1OrPayload.enableLiveNews ?? true
    state.enableHistoricalNews = country1OrPayload.enableHistoricalNews ?? false
    state.liveNewsLimit = country1OrPayload.liveNewsLimit ?? 5
    state.historicalNewsLimit = country1OrPayload.historicalNewsLimit ?? 5
  } else {
    state.country1 = country1OrPayload || ''
    state.country2 = country2 || ''
    state.simulationRequirement = requirement || ''
    state.enableLiveNews = true
    state.enableHistoricalNews = false
    state.liveNewsLimit = 5
    state.historicalNewsLimit = 5
  }
  state.isPending = true
}

export function getPendingUpload() {
  return {
    country1: state.country1,
    country2: state.country2,
    simulationRequirement: state.simulationRequirement,
    enableLiveNews: state.enableLiveNews,
    enableHistoricalNews: state.enableHistoricalNews,
    liveNewsLimit: state.liveNewsLimit,
    historicalNewsLimit: state.historicalNewsLimit,
    isPending: state.isPending
  }
}

export function clearPendingUpload() {
  state.country1 = ''
  state.country2 = ''
  state.simulationRequirement = ''
  state.enableLiveNews = true
  state.enableHistoricalNews = false
  state.liveNewsLimit = 5
  state.historicalNewsLimit = 5
  state.isPending = false
}

export default state
