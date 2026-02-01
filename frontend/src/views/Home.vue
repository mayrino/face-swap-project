<template>
  <div class="home">
    <nav class="navigation">
      <router-link to="/" class="nav-link" active-class="active">{{ $t('common.home') }}</router-link>
      <router-link to="/history" class="nav-link" active-class="active">{{ $t('common.history') }}</router-link>
      <router-link to="/settings" class="nav-link" active-class="active">{{ $t('common.settings') }}</router-link>
    </nav>
    
    <h2>{{ $t('common.title') }}</h2>
    <p>{{ $t('home.subtitle') }}</p>
    
    <div class="swap-container">
      <div class="three-column-grid">
        <!-- Source File Column -->
        <div class="file-column">
          <h3>{{ $t('home.sourceTitle') }}</h3>
          <Uploader 
            ref="sourceUploader"
            accept="image/*" 
            @file-selected="onSourceFileSelected" 
          />
        </div>
        
        <!-- Target File Column -->
        <div class="file-column">
          <h3>{{ $t('home.targetTitle') }}</h3>
          <Uploader 
            ref="targetUploader"
            accept="image/*,video/*" 
            @file-selected="onTargetFileSelected" 
          />
        </div>
        
        <!-- Result File Column -->
        <div class="file-column">
          <h3>{{ $t('home.resultTitle') }}</h3>
          <div class="result-container" v-if="resultUrl">
            <div class="result-placeholder" >
            <p>{{ $t('home.resultPlaceholder') }}</p>
          </div>
            <div v-if="isResultVideo" class="result-video">
              <VideoPlayer :video-src="resultUrl" :show-controls="true" />
            </div>
            <div v-else class="result-image">
              <img :src="resultUrl" :alt="$t('home.resultTitle')" />
            </div>
            <div class="button-group">
              <button @click="previewResult" class="preview-btn">{{ $t('common.preview') }}</button>
              <button @click="downloadResult" class="download-btn">{{ $t('common.download') }}</button>
            </div>
          </div>
          <div class="empty-result-placeholder" v-else>
            <p>{{ $t('home.waitingResult') }}</p>
          </div>
        </div>
      </div>
    </div>
    
    <div class="action-section" v-if="sourceFile && targetFile">
      <button @click="submitSwapTask" :disabled="isSubmitting" class="swap-btn">
        {{ isSubmitting ? $t('common.processing') : $t('home.startSwap') }}
      </button>
      
      <!-- Modal for progress display -->
      <div v-if="isSubmitting" class="modal-overlay" @click="closeModal">
        <div class="modal-content" @click.stop>
          <h3>{{ $t('home.processingModalTitle') }}</h3>
          <ProgressBar 
            :progress="taskProgress" 
            :status-message="taskStatusMessage" 
          />
          <button @click="cancelTask" :disabled="!taskId" class="cancel-btn">{{ $t('common.cancel') }}</button>
        </div>
      </div>
      
    </div>
    
    <!-- Notification Area - Positioned in the results area -->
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
  </div>
</template>

<script>
import Uploader from '../components/Uploader.vue'
import ProgressBar from '../components/ProgressBar.vue'
import VideoPlayer from '../components/VideoPlayer.vue'
import { submitTask, getTaskStatus, uploadFile, cancelTask, getSettings } from '../api/index.js'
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
      pollInterval: null,
      sseSource: null, // For SSE connection
      simulatedProgressInterval: null, // For smooth visual progress
      lastBackendProgress: 0, // Track actual backend progress
      notifications: [],  // Array to store notifications
      showModal: false,
      settings: {
        swapIntensity: 80,
        quality: 'medium',
        detectionThreshold: 0.5,
        autoDownload: false,
        gpuAcceleration: true,
        enableFaceEnhancement: true,
        preserveOriginalColors: false,
        timeout: 300
      }
    }
  },
  created() {
    logger.info('Home component created');
    this.loadSettings();
  },
  computed: {
    isResultVideo() {
      return this.resultUrl && this.resultUrl.endsWith('.mp4')
    }
  },
  methods: {
    async loadSettings() {
      // First load from localStorage for immediate use
      const savedSettings = localStorage.getItem('faceSwapSettings')
      if (savedSettings) {
        try {
          this.settings = {
            ...this.settings,
            ...JSON.parse(savedSettings)
          }
        } catch (e) {
          logger.error('Failed to load local settings:', e)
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
            gpuAcceleration: backendSettings.gpuAcceleration,
            enableFaceEnhancement: backendSettings.enableFaceEnhancement,
            preserveOriginalColors: backendSettings.preserveOriginalColors,
            timeout: backendSettings.timeout
          }
        }
      } catch (e) {
        logger.error('Failed to load backend settings:', e)
      }
    },
    onSourceFileSelected(file) {
      logger.info('Source file selected:', file.name);
      this.sourceFile = file
    },
    onTargetFileSelected(file) {
      logger.info('Target file selected:', file.name);
      this.targetFile = file
    },
    
    // Method to add a notification
    addNotification(message, type = 'error') {
      const notification = {
        message,
        type, // 'error', 'warning', 'success', etc.
        timestamp: Date.now()
      };
      this.notifications.push(notification);
      
      // Auto-remove notification after 5 seconds
      setTimeout(() => {
        this.removeNotificationByMessage(message);
      }, 5000);
    },
    
    // Method to remove a notification by index
    removeNotification(index) {
      this.notifications.splice(index, 1);
    },
    
    // Method to remove a notification by message
    removeNotificationByMessage(message) {
      const index = this.notifications.findIndex(n => n.message === message);
      if (index !== -1) {
        this.notifications.splice(index, 1);
      }
    },
    
    // Method to clear all notifications
    clearNotifications() {
      this.notifications = [];
    },
    
    // Method to clear previous results and notifications
    clearPreviousResults() {
      this.resultUrl = null;
      this.taskProgress = 0;
      this.taskStatusMessage = '';
      this.clearNotifications();
    },
    
    // Method to clear selected files
    clearSelectedFiles() {
      this.sourceFile = null;
      this.targetFile = null;
      
      // Also clear the file previews in the Uploader components
      // We need to access the child components to clear their state
      if (this.$refs.sourceUploader && this.$refs.sourceUploader.clearSelection) {
        this.$refs.sourceUploader.clearSelection();
      }
      if (this.$refs.targetUploader && this.$refs.targetUploader.clearSelection) {
        this.$refs.targetUploader.clearSelection();
      }
    },
    
    // Method to cancel the current task
    async cancelTask() {
      if (!this.taskId) {
        this.addNotification(this.$t('home.notifications.noTaskToCancel'), 'error');
        this.resetTaskState();
        return;
      }
      
      try {
        // Send cancel request to backend
        await cancelTask(this.taskId);
        this.addNotification(this.$t('home.notifications.cancelRequestSent'), 'warning');
        
        // Update task status to show cancellation in progress
        this.taskStatusMessage = this.$t('home.notifications.cancelling');
        
        // Stop SSE and simulated progress
        this.cleanupSSE();
        if (this.pollInterval) {
          clearInterval(this.pollInterval);
          this.pollInterval = null;
        }
        this.stopSimulatedProgress();
        
        // Forcefully reset task state
        this.isSubmitting = false;
        this.taskProgress = 0;
        this.taskStatusMessage = this.$t('home.status.cancelled');
            
        // Clear the task ID
        this.taskId = null;
      } catch (error) {
        console.error('Failed to cancel task:', error);
        this.addNotification(this.$t('common.error'), 'error');
        
        // Still reset the state even if the API call fails
        if (this.pollInterval) {
          clearInterval(this.pollInterval);
          this.pollInterval = null;
        }
        this.stopSimulatedProgress();
        this.isSubmitting = false;
        this.taskId = null;
      }
    },
    
    // Method to close the modal
    closeModal() {
      // Only close if not currently submitting a task
      if (!this.isSubmitting) {
        this.showModal = false;
      }
    },
    async submitSwapTask() {
      logger.info('Submitting swap task', { hasSource: !!this.sourceFile, hasTarget: !!this.targetFile });
      
      // Clear previous results and notifications when starting a new task
      this.clearPreviousResults();
      
      if (!this.sourceFile || !this.targetFile) {
        logger.warn('Missing source or target file');
        this.addNotification(this.$t('home.notifications.selectFiles'), 'error');
        return
      }
      
      this.isSubmitting = true
      this.taskProgress = 0
      this.taskStatusMessage = this.$t('home.notifications.submitTask')
      
      try {
        // Upload source file
        this.taskStatusMessage = this.$t('home.notifications.uploadSource')
        logger.info('Uploading source file:', this.sourceFile.name);
        let sourceUrl, targetUrl;
        
        try {
          const sourceResponse = await uploadFile(this.sourceFile);
          sourceUrl = sourceResponse.url;
        } catch (sourceError) {
          logger.error('Failed to upload source file:', sourceError);
          this.addNotification(this.$t('home.notifications.taskFailed', { error: sourceError.message }), 'error');
          this.resetTaskState();
          return;
        }
        
        // Upload target file
        this.taskStatusMessage = this.$t('home.notifications.uploadTarget')
        logger.info('Uploading target file:', this.targetFile.name);
        try {
          const targetResponse = await uploadFile(this.targetFile);
          targetUrl = targetResponse.url;
        } catch (targetError) {
          logger.error('Failed to upload target file:', targetError);
          this.addNotification(this.$t('home.notifications.taskFailed', { error: targetError.message }), 'error');
          this.resetTaskState();
          return;
        }
        
        // Submit the face swap task to the backend
        this.taskStatusMessage = this.$t('home.notifications.submitTask')
        try {
          const taskResponse = await submitTask(sourceUrl, targetUrl, this.settings);
          this.taskId = taskResponse.id;
          
          // Start SSE connection for task status and progress
          this.startSSEConnection();
        } catch (taskError) {
          logger.error('Failed to submit task:', taskError);
          this.addNotification(`任务提交失败: ${taskError.message}`, 'error');
          this.resetTaskState();
        }
      } catch (error) {
        logger.error('Failed to submit task:', error);
        this.addNotification('提交任务失败，请重试', 'error');
        this.resetTaskState();
      }
    },
    async startSSEConnection() {
      if (!this.taskId) return;
      
      logger.info('Starting SSE connection for task:', this.taskId);
      
      // Close existing SSE connection if any
      if (this.sseSource) {
        this.sseSource.close();
      }
      
      // Start simulated progress for smooth visual feedback
      this.startSimulatedProgress();
      
      const API_BASE_URL = window.location.hostname === 'localhost' ? 'http://localhost:8000/api/v1' : '/api/v1';
      const sseUrl = API_BASE_URL.endsWith('/api/v1') ? `${API_BASE_URL}/sse/${this.taskId}` : `${API_BASE_URL}/api/v1/sse/${this.taskId}`
      this.sseSource = new EventSource(sseUrl);
      
      this.sseSource.onmessage = (event) => {
        try {
          const sseEvent = JSON.parse(event.data);
          logger.info('Received SSE update:', sseEvent);
          
          // The structure from sse.py is { type: string, data: object, ... }
          const data = sseEvent.data || {};
          
          if (data.status) {
            const statusText = this.$t(`home.status.${data.status}`);
            this.taskStatusMessage = this.$t('common.status', { status: statusText });
            if (data.message) {
              this.taskStatusMessage = data.message;
            }
            
            // Show status as notification if it's validation or a special note
            if (data.status === 'validating' && data.message) {
              this.addNotification(data.message, 'warning');
            }
          }
          
          if (data.progress !== undefined) {
            this.lastBackendProgress = data.progress;
          }
          
          if (data.status === 'completed') {
            this.taskProgress = 100;
            if (data.result_url) {
              this.resultUrl = data.result_url;
              // Auto-download if setting is enabled
              if (this.settings.autoDownload) {
                this.$nextTick(() => {
                  this.downloadResult();
                });
              }
            }
            logger.info('Task completed via SSE');
            this.cleanupSSE();
            this.resetTaskState();
          } else if (data.status === 'failed' || data.status === 'error') {
            this.taskProgress = 0;
            this.taskStatusMessage = this.$t('home.notifications.taskFailed', { error: data.message || 'Unknown' });
            logger.error('Task failed via SSE:', data.message);
            this.cleanupSSE();
            this.resetTaskState();
            this.addNotification(this.$t('home.notifications.taskFailed', { error: data.message || 'Unknown' }), 'error');
          } else if (data.status === 'cancelled') {
            this.taskProgress = 0;
            this.taskStatusMessage = this.$t('home.status.cancelled');
            logger.info('Task cancelled via SSE');
            this.cleanupSSE();
            this.resetTaskState();
            this.addNotification(this.$t('home.status.cancelled'), 'warning');
          }
        } catch (error) {
          logger.error('Error parsing SSE message:', error);
        }
      };
      
      this.sseSource.onerror = (error) => {
        logger.error('SSE connection error:', error);
        // Fallback to polling if SSE fails
        this.cleanupSSE();
        this.startPollingTaskStatus();
      };
    },
    
    cleanupSSE() {
      if (this.sseSource) {
        this.sseSource.close();
        this.sseSource = null;
      }
    },
    
    async startPollingTaskStatus() {
      logger.info('Starting to poll task status:', this.taskId);
      
      // Start simulated progress for smooth visual feedback
      this.startSimulatedProgress();
      
      this.pollInterval = setInterval(async () => {
        try {
          const taskStatus = await getTaskStatus(this.taskId);
          logger.info('Received task status:', taskStatus);
          
          // Update UI based on task status
          const statusText = this.$t(`home.status.${taskStatus.status}`);
          this.taskStatusMessage = this.$t('common.status', { status: statusText });
          
          // Map task status to progress
          switch(taskStatus.status) {
            case 'pending':
              this.lastBackendProgress = 10;
              break;
            case 'processing':
              // Estimate progress based on time if no specific progress is provided
              if (taskStatus.progress !== undefined) {
                this.lastBackendProgress = taskStatus.progress;
              } else {
                // If backend doesn't provide specific progress, gradually increase from last known progress
                this.lastBackendProgress = Math.min(this.lastBackendProgress + 5, 90);
              }
              break;
            case 'completed':
              this.lastBackendProgress = 100;
              this.taskProgress = 100; // Set final progress immediately
              if (taskStatus.result_url) {
                this.resultUrl = taskStatus.result_url;
                // Auto-download if setting is enabled
                if (this.settings.autoDownload) {
                  this.$nextTick(() => {
                    this.downloadResult();
                  });
                }
              }
              logger.info('Task completed, showing result');
              this.stopSimulatedProgress(); // Stop simulated progress
              clearInterval(this.pollInterval);
              
              // Don't clear the selected files - keep them visible for comparison
              
              this.resetTaskState();
              break;
            case 'cancelled':
              this.lastBackendProgress = 0;
              this.taskProgress = 0;
              this.taskStatusMessage = this.$t('home.status.cancelled');
              logger.info('Task cancelled');
              this.stopSimulatedProgress(); // Stop simulated progress
              clearInterval(this.pollInterval);
              this.resetTaskState();
              this.addNotification(this.$t('home.status.cancelled'), 'warning');
              break;
            case 'failed':
              this.lastBackendProgress = 0;
              this.taskProgress = 0;
              this.taskStatusMessage = this.$t('home.notifications.taskFailed', { error: taskStatus.error_message || 'Unknown' });
              logger.error('Task failed:', taskStatus.error_message);
              this.stopSimulatedProgress(); // Stop simulated progress
              clearInterval(this.pollInterval);
              this.resetTaskState();
              this.addNotification(this.$t('home.notifications.taskFailed', { error: taskStatus.error_message || 'Unknown' }), 'error');
              break;
            default:
              this.lastBackendProgress = 30;
          }
        } catch (error) {
          logger.error('Error polling task status:', error);
          this.stopSimulatedProgress(); // Stop simulated progress
          clearInterval(this.pollInterval);
          this.resetTaskState();
          this.addNotification('获取任务状态失败', 'error');
        }
      }, 5000); // Poll every 5 seconds to reduce network load
    },
    
    // Start simulated progress for smooth visual feedback
    startSimulatedProgress() {
      if (this.simulatedProgressInterval) {
        clearInterval(this.simulatedProgressInterval);
      }
      
      // Gradually increase progress from current to lastBackendProgress
      this.simulatedProgressInterval = setInterval(() => {
        if (this.taskProgress < this.lastBackendProgress) {
          // Increase visual progress gradually
          const increment = Math.max(1, (this.lastBackendProgress - this.taskProgress) / 10);
          this.taskProgress = Math.min(this.taskProgress + increment, this.lastBackendProgress);
        }
      }, 100); // Update visual progress every 100ms for smooth animation
    },
    
    // Stop simulated progress
    stopSimulatedProgress() {
      if (this.simulatedProgressInterval) {
        clearInterval(this.simulatedProgressInterval);
        this.simulatedProgressInterval = null;
      }
    },
    
    previewResult() {
      logger.info('Preview result button clicked');
      if (!this.resultUrl) {
        logger.warn('No result URL available for preview');
        this.addNotification(this.$t('home.notifications.previewNotAvailable'), 'error');
        return;
      }
      
      try {
        // Open the result in a new tab for preview
        window.open(this.resultUrl, '_blank', 'noopener,noreferrer');
        logger.info('Preview opened successfully');
        this.addNotification(this.$t('home.notifications.previewOpened'), 'success');
      } catch (error) {
        logger.error('Error opening preview:', error);
        this.addNotification(this.$t('common.error'), 'error');
      }
    },
    
    simulateTaskProgress() {
      // This method is deprecated, using actual backend polling instead
    },
    resetTaskState() {
      logger.info('Resetting task state');
      this.isSubmitting = false
      this.cleanupSSE();
      if (this.pollInterval) {
        logger.info('Clearing poll interval');
        clearInterval(this.pollInterval)
        this.pollInterval = null
      }
      this.stopSimulatedProgress(); // Also stop simulated progress
      this.taskId = null; // Clear task ID
      this.taskProgress = 0;
      this.lastBackendProgress = 0; // Reset backend progress for next run
      this.taskStatusMessage = '';
    },
    async downloadResult() {
      logger.info('Download result button clicked');
      if (!this.resultUrl) {
        logger.warn('No result URL available for download');
        this.addNotification(this.$t('home.notifications.downloadNotAvailable'), 'error');
        return;
      }
      
      try {
        // Fetch the file content as a blob
        const response = await fetch(this.resultUrl);
        
        if (!response.ok) {
          throw new Error(`下载失败: ${response.status} ${response.statusText}`);
        }
        
        const blob = await response.blob();
        
        // Create a temporary link element
        const link = document.createElement('a');
        
        // Create a URL for the blob
        const url = URL.createObjectURL(blob);
        
        // Set the href to the blob URL
        link.href = url;
        
        // Get filename from the original URL or create a default name
        const urlParts = this.resultUrl.split('/');
        const fileName = urlParts[urlParts.length - 1] || 'face-swap-result';
        
        // Set the download attribute with the filename
        link.setAttribute('download', fileName);
        
        // Make the link invisible
        link.style.display = 'none';
        
        // Append the link to the body
        document.body.appendChild(link);
        
        // Programmatically click the link
        link.click();
        
        // Remove the link from the document
        document.body.removeChild(link);
        
        // Clean up the blob URL to free memory
        URL.revokeObjectURL(url);
        
        logger.info('Download initiated successfully');
        this.addNotification(this.$t('home.notifications.downloadStarted'), 'success');
      } catch (error) {
        logger.error('Error initiating download:', error);
        
        // Fallback: try the traditional download approach
        try {
          const link = document.createElement('a');
          link.href = this.resultUrl;
          const urlParts = this.resultUrl.split('/');
          const fileName = urlParts[urlParts.length - 1] || 'face-swap-result';
          link.setAttribute('download', fileName);
          link.style.display = 'none';
          document.body.appendChild(link);
          link.click();
          document.body.removeChild(link);
          
          this.addNotification(this.$t('home.notifications.downloadStarted'), 'success');
        } catch {
          this.addNotification(this.$t('common.error'), 'error');
        }
      }
    }
  },
  beforeUnmount() {
    this.cleanupSSE();
    if (this.pollInterval) {
      clearInterval(this.pollInterval)
    }
    if (this.simulatedProgressInterval) {
      clearInterval(this.simulatedProgressInterval)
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
  margin: 30px 0;
}

.three-column-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 20px;
  width: 100%;
}

.file-column {
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
  background-color: #fafafa;
  min-width: 250px;
}

.file-column h3 {
  margin-top: 0;
  margin-bottom: 15px;
  color: #333;
  text-align: center;
  font-size: 1.1em;
}

.result-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 15px;
}

.empty-result-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 200px;
  background-color: #f8f9fa;
  border-radius: 8px;
  border: 1px dashed #ccc;
  color: #666;
  font-style: italic;
}

.result-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  width: 100%;
  height: 200px;
  background-color: #f8f9fa;
  border-radius: 8px;
  border: 1px dashed #ccc;
  color: #666;
  font-style: italic;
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

.notification-area {
  margin: 20px 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  width: 100%;
}

.notification {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-radius: 4px;
  width: 100%;
  max-width: 600px;
  box-sizing: border-box;
  font-size: 14px;
  cursor: pointer;
  animation: slideIn 0.3s ease;
  transition: opacity 0.3s ease;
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

.notification.success {
  background-color: #d4edda;
  color: #155724;
  border: 1px solid #c3e6c3;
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
    transform: translateX(-100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.result-image img {
  max-width: 100%;
  max-height: 300px;
  object-fit: contain;
  border: 1px solid #eee;
  border-radius: 8px;
}

.button-group {
  display: flex;
  gap: 10px;
  justify-content: center;
}

.preview-btn {
  padding: 10px 20px;
  background-color: #17a2b8;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.preview-btn:hover {
  background-color: #138496;
}

.download-btn {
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

.cancel-btn {
  margin-top: 15px;
  padding: 8px 20px;
  background-color: #dc3545;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.cancel-btn:hover:not(:disabled) {
  background-color: #c82333;
}

.cancel-btn:disabled {
  background-color: #e9ecef;
  color: #6c757d;
  cursor: not-allowed;
  border: 1px solid #dee2e6;
}

/* Modal styles for progress display */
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
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 30px;
  border-radius: 12px;
  max-width: 500px;
  width: 90%;
  text-align: center;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
}

.modal-content h3 {
  margin-top: 0;
  margin-bottom: 20px;
}

/* Responsive Design */
@media screen and (max-width: 768px) {
  .home {
    padding: 15px;
  }

  .home h2 {
    font-size: 1.5rem;
  }

  .home p {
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

  .swap-container {
    margin: 20px 0;
  }

  .three-column-grid {
    grid-template-columns: 1fr;
    gap: 15px;
  }

  .file-column {
    padding: 15px;
    min-width: unset;
  }

  .file-column h3 {
    font-size: 1rem;
  }

  .empty-result-placeholder,
  .result-placeholder {
    height: 150px;
  }

  .result-image img {
    max-height: 200px;
  }

  .button-group {
    flex-direction: column;
    gap: 8px;
  }

  .preview-btn,
  .download-btn {
    width: 100%;
    padding: 12px 20px;
  }

  .action-section {
    margin: 20px 0;
  }

  .swap-btn {
    width: 100%;
    padding: 14px 20px;
    font-size: 1rem;
  }

  .modal-content {
    padding: 20px;
    margin: 15px;
    width: calc(100% - 30px);
  }

  .notification {
    max-width: 100%;
  }
}

@media screen and (max-width: 480px) {
  .home {
    padding: 10px;
  }

  .home h2 {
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

  .file-column {
    padding: 12px;
  }

  .empty-result-placeholder,
  .result-placeholder {
    height: 120px;
    font-size: 0.85rem;
  }

  .result-image img {
    max-height: 150px;
  }

  .cancel-btn {
    width: 100%;
    margin-top: 10px;
  }
}

@media screen and (min-width: 769px) and (max-width: 1024px) {
  .three-column-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .file-column:last-child {
    grid-column: span 2;
  }
}
</style>