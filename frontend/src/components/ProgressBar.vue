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
      <span v-else-if="progress === 0">等待处理</span>
      <span v-else-if="progress < 100">处理中...</span>
      <span v-else>完成!</span>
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
  transition: width 0.3s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.progress-fill.processing {
  background: linear-gradient(90deg, #007bff, #0056b3);
}

.progress-fill.completed {
  background: linear-gradient(90deg, #28a745, #218838);
}

.progress-text {
  color: white;
  font-size: 12px;
  font-weight: bold;
  text-shadow: 1px 1px 2px rgba(0, 0, 0, 0.5);
}

.progress-status {
  margin-top: 8px;
  font-size: 14px;
  color: #666;
}
</style>