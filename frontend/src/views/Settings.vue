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
  </div>
</template>

<script>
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
        saveLocation: 'local',
        language: localStorage.getItem('language') || 'en',
        enableFaceEnhancement: true,
        preserveOriginalColors: false,
        timeout: 300
      }
    }
  },
  mounted() {
    this.loadSettings()
  },
  methods: {
    loadSettings() {
      const savedSettings = localStorage.getItem('faceSwapSettings')
      if (savedSettings) {
        try {
          this.settings = {
            ...this.settings,
            ...JSON.parse(savedSettings)
          }
        } catch (e) {
          console.error('加载设置失败:', e)
        }
      }
    },
    saveSettings() {
      localStorage.setItem('faceSwapSettings', JSON.stringify(this.settings))
      localStorage.setItem('language', this.settings.language)
      this.$emit('settings-changed', this.settings)
      alert(this.$t('settings.actions.saved'))
    },
    changeLanguage() {
      this.$i18n.locale = this.settings.language
      this.saveSettings()
    },
    resetToDefaults() {
      if (confirm(this.$t('settings.actions.resetConfirm'))) {
        this.settings = {
          swapIntensity: 80,
          quality: 'medium',
          detectionThreshold: 0.5,
          autoDownload: false,
          emailNotification: false,
          saveLocation: 'local',
          language: 'en',
          enableFaceEnhancement: true,
          preserveOriginalColors: false,
          timeout: 300
        }
        this.$i18n.locale = 'en'
        this.saveSettings()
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
</style>