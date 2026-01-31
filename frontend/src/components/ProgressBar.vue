<template>
  <div class="progress-container">
    <div class="progress-bar">
      <div 
        class="progress-fill" 
        :style="{ width: progress + '%' }"
        :class="{ completed: progress >= 100, processing: progress > 0 && progress < 100 }"
      >
        <span class="progress-text">{{ Math.round(progress) }}%</span>
      </div>
    </div>
    <div class="progress-status">
      <span v-if="statusMessage">{{ statusMessage }}</span>
      <span v-else-if="progress === 0">{{ $t('progressbar.waiting') }}</span>
      <span v-else-if="progress < 100">{{ $t('progressbar.processing') }}</span>
      <span v-else>{{ $t('progressbar.completed') }}</span>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ProgressBar',
  props: {
    progress: {
      type: Number,
      required: true,
      validator: value => value >= 0 && value <= 100
    },
    statusMessage: {
      type: String,
      default: null
    }
  }
}
</script>

<style scoped>
.progress-container {
  margin: 20px 0;
}

.progress-bar {
  width: 100%;
  height: 24px;
  border-radius: 12px;
  background-color: #e0e0e0;
  overflow: hidden;
  position: relative;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #007bff, #0056b3);
  transition: width 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.progress-fill::before {
  content: '';
  position: absolute;
  top: 0;
  left: -50%;
  width: 50%;
  height: 100%;
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.8), rgba(255, 255, 255, 0.1));
  animation: shine 1.2s infinite linear;
  z-index: 1;
}

.progress-text {
  position: relative;
  z-index: 2;
  color: white;
  font-size: 12px;
  font-weight: bold;
  text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.5);
}

.progress-fill.processing {
  background: linear-gradient(90deg, #007bff, #0056b3);
}

.progress-fill.processing::before {
  animation: shine 1.2s infinite linear;
}

.progress-fill.completed {
  background: linear-gradient(90deg, #28a745, #218838);
}

.progress-fill.completed::before {
  animation: none;
}

@keyframes shine {
  0% {
    left: -50%;
  }
  100% {
    left: 100%;
  }
}

.progress-status {
  margin-top: 8px;
  font-size: 14px;
  color: #666;
}
</style>