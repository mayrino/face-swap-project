<template>
  <div class="settings">
    <nav class="navigation">
      <router-link to="/" class="nav-link" active-class="active">{{ $t('common.home') }}</router-link>
      <router-link to="/history" class="nav-link" active-class="active">{{ $t('common.history') }}</router-link>
      <router-link to="/settings" class="nav-link" active-class="active">{{ $t('common.settings') }}</router-link>
    </nav>
    
    <h2>{{ $t('settings.title') }}</h2>
    <p>{{ $t('settings.subtitle') }}</p>
    
    <div class="settings-container">
      <div class="setting-group">
        <h3>{{ $t('settings.groups.parameters') }}</h3>
        
        <div class="setting-item">
          <label>{{ $t('settings.labels.intensity') }}</label>
          <input 
            type="range" 
            min="0" 
            max="100" 
            v-model.number="settings.swapIntensity" 
            @change="saveSettings"
          />
          <span class="value">{{ settings.swapIntensity }}%</span>
        </div>
        
        <div class="setting-item">
          <label>{{ $t('settings.labels.quality') }}</label>
          <select v-model="settings.quality" @change="saveSettings">
            <option value="low">{{ $t('settings.values.low') }}</option>
            <option value="medium">{{ $t('settings.values.medium') }}</option>
            <option value="high">{{ $t('settings.values.high') }}</option>
          </select>
        </div>
        
        <div class="setting-item">
          <label>{{ $t('settings.labels.detectionThreshold') }}</label>
          <input 
            type="range" 
            min="0.1" 
            max="0.9" 
            step="0.1" 
            v-model.number="settings.detectionThreshold" 
            @change="saveSettings"
          />
          <span class="value">{{ settings.detectionThreshold }}</span>
        </div>
      </div>
      
      <div class="setting-group">
        <h3>{{ $t('settings.groups.preferences') }}</h3>
        
        <div class="setting-item checkbox">
          <input 
            type="checkbox" 
            id="autoDownload" 
            v-model="settings.autoDownload" 
            @change="saveSettings"
          />
          <label for="autoDownload">{{ $t('settings.labels.autoDownload') }}</label>
        </div>
        
        <div class="setting-item checkbox">
          <input 
            type="checkbox" 
            id="emailNotification" 
            v-model="settings.emailNotification" 
            @change="saveSettings"
          />
          <label for="emailNotification">{{ $t('settings.labels.emailNotification') }}</label>
        </div>
        
        <div class="setting-item checkbox">
          <input 
            type="checkbox" 
            id="gpuAcceleration" 
            v-model="settings.gpuAcceleration" 
            @change="saveSettings"
          />
          <label for="gpuAcceleration">{{ $t('settings.labels.gpuAcceleration') }}</label>
        </div>
        
        <div class="setting-item">
          <label>{{ $t('settings.labels.saveLocation') }}</label>
          <select v-model="settings.saveLocation" @change="saveSettings">
            <option value="local">{{ $t('settings.values.local') }}</option>
            <option value="cloud">{{ $t('settings.values.cloud') }}</option>
          </select>
        </div>

        <div class="setting-item">
          <label>{{ $t('settings.labels.language') }}</label>
          <select v-model="settings.language" @change="changeLanguage">
            <option value="en">English (US)</option>
            <option value="zh">简体中文</option>
          </select>
        </div>
      </div>
      
      <div class="setting-group">
        <h3>{{ $t('settings.groups.advanced') }}</h3>
        
        <div class="setting-item checkbox">
          <input 
            type="checkbox" 
            id="enableFaceEnhancement" 
            v-model="settings.enableFaceEnhancement" 
            @change="saveSettings"
          />
          <label for="enableFaceEnhancement">{{ $t('settings.labels.faceEnhancement') }}</label>
        </div>
        
        <div class="setting-item checkbox">
          <input 
            type="checkbox" 
            id="preserveOriginalColors" 
            v-model="settings.preserveOriginalColors" 
            @change="saveSettings"
          />
          <label for="preserveOriginalColors">{{ $t('settings.labels.preserveSkin') }}</label>
        </div>
        
        <div class="setting-item">
          <label>{{ $t('settings.labels.timeout') }}</label>
          <input 
            type="number" 
            min="30" 
            max="3600" 
            v-model.number="settings.timeout" 
            @change="saveSettings"
          />
        </div>
      </div>
    </div>
    
    <div class="action-buttons">
      <button @click="resetToDefaults" class="reset-btn">{{ $t('settings.actions.reset') }}</button>
      <button @click="saveSettings" class="save-btn">{{ $t('settings.actions.save') }}</button>
    </div>
    
    <!-- Notification Area -->
    <div class="notification-area" v-if="notifications.length > 0">
      <div 
        v-for="(notification, index) in notifications" 
        :key="index" 
        :class="['notification', notification.type]"
        @click="removeNotification(index)"
      >
        <span class="notification-message">{{ notification.message }}</span>
        <span class="notification-close">&times;</span>
      </div>
    </div>
    
    <!-- Confirm Dialog -->
    <div v-if="showConfirmDialog" class="modal-overlay" @click="cancelReset">
      <div class="modal-content" @click.stop>
        <h3>{{ $t('settings.actions.resetConfirmTitle') }}</h3>
        <p>{{ $t('settings.actions.resetConfirm') }}</p>
        <div class="modal-buttons">
          <button @click="cancelReset" class="cancel-btn">{{ $t('common.cancel') }}</button>
          <button @click="confirmReset" class="confirm-btn">{{ $t('settings.actions.confirm') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { getSettings, saveSettings as saveSettingsAPI, resetSettings as resetSettingsAPI } from '../api/index.js'

export default {
  name: 'Settings',
  data() {
    return {
      settings: {
        swapIntensity: 80,
        quality: 'medium',
        detectionThreshold: 0.5,
        autoDownload: false,
        emailNotification: false,
        gpuAcceleration: true,
        saveLocation: 'local',
        language: localStorage.getItem('language') || 'en',
        enableFaceEnhancement: false,
        preserveOriginalColors: true,
        timeout: 300
      },
      notifications: [],
      showConfirmDialog: false,
      isSaving: false
    }
  },
  mounted() {
    this.loadSettings()
  },
  methods: {
    async loadSettings() {
      // First try to load from localStorage for immediate display
      const savedSettings = localStorage.getItem('faceSwapSettings')
      if (savedSettings) {
        try {
          this.settings = {
            ...this.settings,
            ...JSON.parse(savedSettings)
          }
        } catch (e) {
          console.error('Failed to load local settings:', e)
        }
      }
      
      // Then try to sync with backend
      try {
        const backendSettings = await getSettings()
        if (backendSettings && backendSettings.updatedAt) {
          this.settings = {
            swapIntensity: backendSettings.swapIntensity,
            quality: backendSettings.quality,
            detectionThreshold: backendSettings.detectionThreshold,
            autoDownload: backendSettings.autoDownload,
            emailNotification: backendSettings.emailNotification,
            gpuAcceleration: backendSettings.gpuAcceleration,
            saveLocation: backendSettings.saveLocation,
            language: backendSettings.language,
            enableFaceEnhancement: backendSettings.enableFaceEnhancement,
            preserveOriginalColors: backendSettings.preserveOriginalColors,
            timeout: backendSettings.timeout
          }
          // Sync to localStorage
          localStorage.setItem('faceSwapSettings', JSON.stringify(this.settings))
          localStorage.setItem('language', this.settings.language)
          this.$i18n.locale = this.settings.language
        }
      } catch (e) {
        console.error('Failed to load backend settings:', e)
      }
    },
    saveSettings() {
      this.doSaveSettings()
    },
    async doSaveSettings() {
      if (this.isSaving) return
      this.isSaving = true
      
      try {
        // Save to localStorage first for immediate persistence
        localStorage.setItem('faceSwapSettings', JSON.stringify(this.settings))
        localStorage.setItem('language', this.settings.language)
        this.$emit('settings-changed', this.settings)
        
        // Then sync to backend
        await saveSettingsAPI(this.settings)
        this.addNotification(this.$t('settings.actions.saved'), 'success')
      } catch (e) {
        console.error('Failed to save settings:', e)
        this.addNotification(this.$t('common.error'), 'error')
      } finally {
        this.isSaving = false
      }
    },
    changeLanguage() {
      this.$i18n.locale = this.settings.language
      this.saveSettings()
    },
    resetToDefaults() {
      this.showConfirmDialog = true
    },
    async confirmReset() {
      this.settings = {
        swapIntensity: 80,
        quality: 'medium',
        detectionThreshold: 0.5,
        autoDownload: false,
        emailNotification: false,
        gpuAcceleration: true,
        saveLocation: 'local',
        language: 'en',
        enableFaceEnhancement: false,
        preserveOriginalColors: true,
        timeout: 300
      }
      this.$i18n.locale = 'en'
      this.showConfirmDialog = false
      
      try {
        // Reset on backend
        await resetSettingsAPI()
        // Save defaults to localStorage and backend
        await this.doSaveSettings()
      } catch (e) {
        console.error('Failed to reset settings:', e)
        this.addNotification(this.$t('common.error'), 'error')
      }
    },
    cancelReset() {
      this.showConfirmDialog = false
    },
    addNotification(message, type = 'success') {
      const notification = {
        message,
        type,
        timestamp: Date.now()
      }
      this.notifications.push(notification)
      
      setTimeout(() => {
        this.removeNotificationByMessage(message)
      }, 3000)
    },
    removeNotification(index) {
      this.notifications.splice(index, 1)
    },
    removeNotificationByMessage(message) {
      const index = this.notifications.findIndex(n => n.message === message)
      if (index !== -1) {
        this.notifications.splice(index, 1)
      }
    }
  }
}
</script>

<style scoped>
.settings {
  max-width: 800px;
  margin: 0 auto;
  padding: 20px;
}

.settings-container {
  display: flex;
  flex-direction: column;
  gap: 25px;
}

.setting-group {
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
  background-color: #fafafa;
}

.setting-group h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
}

.setting-item {
  display: flex;
  align-items: center;
  margin-bottom: 15px;
  flex-wrap: wrap;
}

.setting-item:last-child {
  margin-bottom: 0;
}

.setting-item label {
  flex: 1;
  min-width: 150px;
  margin-right: 15px;
  text-align: right;
}

.setting-item input[type="range"] {
  flex: 2;
  min-width: 200px;
}

.setting-item input[type="number"] {
  width: 100px;
  padding: 5px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.setting-item select {
  flex: 1;
  min-width: 150px;
  padding: 5px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.setting-item.checkbox {
  align-items: flex-start;
}

.setting-item.checkbox input {
  margin-top: 4px;
  margin-right: 10px;
}

.setting-item.checkbox label {
  flex: none;
  min-width: auto;
  margin-right: 0;
  text-align: left;
}

.value {
  margin-left: 15px;
  min-width: 40px;
  color: #666;
}

.action-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 15px;
  margin-top: 20px;
}

.reset-btn, .save-btn {
  padding: 10px 20px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
}

.reset-btn {
  background-color: #6c757d;
  color: white;
}

.save-btn {
  background-color: #28a745;
  color: white;
}

.reset-btn:hover, .save-btn:hover {
  opacity: 0.9;
}

.navigation {
  display: flex;
  justify-content: center;
  gap: 20px;
  margin-bottom: 30px;
  padding: 10px;
  background-color: #f8f9fa;
  border-radius: 8px;
}

.nav-link {
  padding: 10px 20px;
  text-decoration: none;
  color: #333;
  border-radius: 4px;
  transition: all 0.3s ease;
}

.nav-link:hover {
  background-color: #e9ecef;
  color: #007bff;
}

.nav-link.active {
  background-color: #007bff;
  color: white;
}

.notification-area {
  position: fixed;
  top: 20px;
  right: 20px;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 350px;
}

.notification {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-radius: 4px;
  box-sizing: border-box;
  font-size: 14px;
  cursor: pointer;
  animation: slideIn 0.3s ease;
  transition: opacity 0.3s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.15);
}

.notification.success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6c3;
}

.notification.error {
  background-color: #f8d7da;
  color: #721c24;
  border: 1px solid #f5c6cb;
}

.notification.warning {
  background-color: #fff3cd;
  color: #856404;
  border: 1px solid #ffeaa7;
}

.notification-message {
  flex-grow: 1;
  margin-right: 8px;
}

.notification-close {
  font-weight: bold;
  font-size: 18px;
  line-height: 1;
}

@keyframes slideIn {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1001;
}

.modal-content {
  background-color: white;
  padding: 25px;
  border-radius: 8px;
  max-width: 400px;
  width: 90%;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.modal-content h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
}

.modal-content p {
  margin-bottom: 20px;
  color: #666;
}

.modal-buttons {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.cancel-btn {
  padding: 8px 16px;
  background-color: #6c757d;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.confirm-btn {
  padding: 8px 16px;
  background-color: #dc3545;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.cancel-btn:hover, .confirm-btn:hover {
  opacity: 0.9;
}

/* Responsive Design */
@media screen and (max-width: 768px) {
  .settings {
    padding: 15px;
  }

  .settings h2 {
    font-size: 1.5rem;
  }

  .settings p {
    font-size: 0.9rem;
  }

  .navigation {
    flex-wrap: wrap;
    gap: 10px;
    padding: 8px;
  }

  .nav-link {
    padding: 8px 12px;
    font-size: 0.9rem;
  }

  .setting-group {
    padding: 15px;
  }

  .setting-group h3 {
    font-size: 1.1rem;
  }

  .setting-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .setting-item label {
    text-align: left;
    min-width: unset;
    margin-right: 0;
    width: 100%;
  }

  .setting-item input[type="range"] {
    width: 100%;
    min-width: unset;
  }

  .setting-item input[type="number"] {
    width: 100%;
  }

  .setting-item select {
    width: 100%;
    min-width: unset;
  }

  .setting-item.checkbox {
    flex-direction: row;
    align-items: center;
  }

  .setting-item.checkbox input {
    margin-right: 10px;
  }

  .setting-item.checkbox label {
    width: auto;
  }

  .value {
    margin-left: 0;
    margin-top: 5px;
  }

  .action-buttons {
    flex-direction: column;
    gap: 10px;
  }

  .reset-btn,
  .save-btn {
    width: 100%;
    padding: 12px 20px;
  }

  .notification-area {
    top: 10px;
    right: 10px;
    left: 10px;
    max-width: unset;
  }

  .modal-content {
    padding: 20px;
    margin: 15px;
    width: calc(100% - 30px);
  }

  .modal-buttons {
    flex-direction: column-reverse;
    gap: 8px;
  }

  .modal-buttons button {
    width: 100%;
  }
}

@media screen and (max-width: 480px) {
  .settings {
    padding: 10px;
  }

  .settings h2 {
    font-size: 1.3rem;
  }

  .navigation {
    flex-direction: column;
    gap: 5px;
  }

  .nav-link {
    text-align: center;
    width: 100%;
  }

  .setting-group {
    padding: 12px;
  }

  .setting-group h3 {
    font-size: 1rem;
  }
}
</style>