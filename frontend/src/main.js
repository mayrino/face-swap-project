import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'
import i18n from './i18n'
import logger from './utils/logger'

// Set logger level to debug in development
logger.setLevel('DEBUG');
logger.info('Application starting...');

// Load language setting from localStorage
const savedSettings = localStorage.getItem('faceSwapSettings')
if (savedSettings) {
  try {
    const settings = JSON.parse(savedSettings)
    if (settings.language) {
      i18n.global.locale = settings.language
      logger.info('Language loaded from settings:', settings.language)
    }
  } catch (e) {
    logger.error('Failed to load language from settings:', e)
  }
} else {
  // Also check direct language setting in localStorage
  const language = localStorage.getItem('language')
  if (language) {
    i18n.global.locale = language
    logger.info('Language loaded from localStorage:', language)
  }
}

const app = createApp(App)

app.use(createPinia())
app.use(i18n)
app.use(router)

app.mount('#app')

logger.info('Application mounted successfully');