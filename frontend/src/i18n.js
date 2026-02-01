import { createI18n } from 'vue-i18n'
import en from './locales/en'
import zh from './locales/zh'

// Get saved language or detect from browser
const savedLocale = localStorage.getItem('language')
const browserLocale = navigator.language.split('-')[0]
const defaultLocale = savedLocale || (['en', 'zh'].includes(browserLocale) ? browserLocale : 'en')

const i18n = createI18n({
  legacy: true, // Set to true to support this.$t in Options API
  locale: defaultLocale,
  fallbackLocale: 'en',
  messages: {
    en,
    zh
  }
})

export default i18n
