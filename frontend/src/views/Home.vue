<template>
  <div class="home">
    <nav class="navigation">
      <router-link to="/" class="nav-link" active-class="active">首页</router-link>
      <router-link to="/history" class="nav-link" active-class="active">历史记录</router-link>
      <router-link to="/settings" class="nav-link" active-class="active">设置</router-link>
    </nav>
    
    <h2>AI Face Swap</h2>
    <p>上传源图片和目标图片/视频，体验AI换脸功能</p>
    
    <div class="swap-container">
      <div class="upload-section">
        <h3>源图片</h3>
        <Uploader 
          accept="image/*" 
          @file-selected="onSourceFileSelected" 
        />
      </div>
      
      <div class="upload-section">
        <h3>目标图片/视频</h3>
        <Uploader 
          accept="image/*,video/*" 
          @file-selected="onTargetFileSelected" 
        />
      </div>
    </div>
    
    <div class="action-section" v-if="sourceFile && targetFile">
      <button @click="submitSwapTask" :disabled="isSubmitting" class="swap-btn">
        {{ isSubmitting ? '处理中...' : '开始换脸' }}
      </button>
      
      <ProgressBar 
        v-if="taskProgress > 0" 
        :progress="taskProgress" 
        :status-message="taskStatusMessage" 
      />
      
      <div v-if="resultUrl" class="result-section">
        <h3>换脸结果</h3>
        <div v-if="isResultVideo" class="result-video">
          <VideoPlayer :video-src="resultUrl" :show-controls="true" />
        </div>
        <div v-else class="result-image">
          <img :src="resultUrl" alt="Face Swap Result" />
        </div>
        <button @click="downloadResult" class="download-btn">下载结果</button>
      </div>
    </div>
  </div>
</template>

<script>
import Uploader from '../components/Uploader.vue'
import ProgressBar from '../components/ProgressBar.vue'
import VideoPlayer from '../components/VideoPlayer.vue'
import { submitTask, getTaskStatus, uploadFile } from '../api/index.js'
import logger from '../utils/logger';

export default {
  name: 'Home',
  components: {
    Uploader,
    ProgressBar,
    VideoPlayer
  },
  data() {
    return {
      sourceFile: null,
      targetFile: null,
      isSubmitting: false,
      taskId: null,
      taskProgress: 0,
      taskStatusMessage: '',
      resultUrl: null,
      pollInterval: null
    }
  },
  created() {
    logger.info('Home component created');
  },
  computed: {
    isResultVideo() {
      return this.resultUrl && this.resultUrl.endsWith('.mp4')
    }
  },
  methods: {
    onSourceFileSelected(file) {
      logger.info('Source file selected:', file.name);
      this.sourceFile = file
    },
    onTargetFileSelected(file) {
      logger.info('Target file selected:', file.name);
      this.targetFile = file
    },
    async submitSwapTask() {
      logger.info('Submitting swap task', { hasSource: !!this.sourceFile, hasTarget: !!this.targetFile });
      
      if (!this.sourceFile || !this.targetFile) {
        logger.warn('Missing source or target file');
        alert('请选择源图片和目标图片/视频')
        return
      }
      
      this.isSubmitting = true
      this.taskProgress = 0
      this.taskStatusMessage = '正在提交任务...'
      
      try {
        // Upload source file
        this.taskStatusMessage = '上传源文件中...'
        logger.info('Uploading source file:', this.sourceFile.name);
        const sourceResponse = await uploadFile(this.sourceFile);
        const sourceUrl = sourceResponse.url;
        
        // Upload target file
        this.taskStatusMessage = '上传目标文件中...'
        logger.info('Uploading target file:', this.targetFile.name);
        const targetResponse = await uploadFile(this.targetFile);
        const targetUrl = targetResponse.url;
        
        // Submit the face swap task to the backend
        this.taskStatusMessage = '提交任务中...'
        const taskResponse = await submitTask(sourceUrl, targetUrl);
        this.taskId = taskResponse.id;
        
        // Start polling for task status
        this.startPollingTaskStatus();
      } catch (error) {
        logger.error('Failed to submit task:', error);
        alert('提交任务失败，请重试')
        this.resetTaskState()
      }
    },
    async startPollingTaskStatus() {
      logger.info('Starting to poll task status:', this.taskId);
      
      this.pollInterval = setInterval(async () => {
        try {
          const taskStatus = await getTaskStatus(this.taskId);
          logger.info('Received task status:', taskStatus);
          
          // Update UI based on task status
          this.taskStatusMessage = `状态: ${taskStatus.status}`;
          
          // Map task status to progress
          switch(taskStatus.status) {
            case 'pending':
              this.taskProgress = 10;
              break;
            case 'processing':
              this.taskProgress = 50;
              break;
            case 'completed':
              this.taskProgress = 100;
              if (taskStatus.result_url) {
                this.resultUrl = taskStatus.result_url;
              }
              logger.info('Task completed, showing result');
              clearInterval(this.pollInterval);
              this.resetTaskState();
              break;
            case 'failed':
              this.taskProgress = 0;
              this.taskStatusMessage = `失败: ${taskStatus.error_message || '未知错误'}`;
              logger.error('Task failed:', taskStatus.error_message);
              clearInterval(this.pollInterval);
              this.resetTaskState();
              alert(`任务失败: ${taskStatus.error_message || '未知错误'}`);
              break;
            default:
              this.taskProgress = 30;
          }
        } catch (error) {
          logger.error('Error polling task status:', error);
          clearInterval(this.pollInterval);
          this.resetTaskState();
          alert('获取任务状态失败');
        }
      }, 2000); // Poll every 2 seconds
    },
    
    simulateTaskProgress() {
      // This method is deprecated, using actual backend polling instead
    },
    resetTaskState() {
      logger.info('Resetting task state');
      this.isSubmitting = false
      if (this.pollInterval) {
        logger.info('Clearing poll interval');
        clearInterval(this.pollInterval)
        this.pollInterval = null
      }
    },
    downloadResult() {
      logger.info('Download result button clicked');
      // In a real implementation, this would trigger a file download
      alert('在实际实现中，这会下载结果文件')
    }
  },
  beforeUnmount() {
    if (this.pollInterval) {
      clearInterval(this.pollInterval)
    }
  }
}
</script>

<style scoped>
.home {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

.swap-container {
  display: flex;
  gap: 20px;
  margin: 30px 0;
  flex-wrap: wrap;
}

.upload-section {
  flex: 1;
  min-width: 300px;
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
}

.action-section {
  text-align: center;
  margin: 30px 0;
}

.swap-btn {
  padding: 12px 30px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
  margin-bottom: 20px;
}

.swap-btn:hover:not(:disabled) {
  background-color: #0056b3;
}

.swap-btn:disabled {
  background-color: #cccccc;
  cursor: not-allowed;
}

.result-section {
  margin-top: 30px;
}

.result-image img {
  max-width: 100%;
  max-height: 500px;
  object-fit: contain;
  border: 1px solid #eee;
  border-radius: 8px;
}

.download-btn {
  margin-top: 15px;
  padding: 10px 20px;
  background-color: #28a745;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.download-btn:hover {
  background-color: #218838;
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