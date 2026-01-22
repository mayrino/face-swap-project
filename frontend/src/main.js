import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { createPinia } from 'pinia'
import logger from './utils/logger'

// Set logger level to debug in development
logger.setLevel('DEBUG');
logger.info('Application starting...');

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')

logger.info('Application mounted successfully');