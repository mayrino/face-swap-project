<template>
  <div class="uploader">
    <div class="upload-area" @dragover="handleDragOver" @drop="handleDrop" @dragleave="handleDragLeave">
      <div class="upload-content">
        <p>{{ $t('uploader.dragDrop') }}</p>
        <input 
          type="file" 
          ref="fileInput" 
          @change="handleFileSelect" 
          style="display: none" 
          :accept="accept"
        />
        <button @click="$refs.fileInput.click()" class="upload-btn">{{ $t('uploader.selectFile') }}</button>
      </div>
    </div>
    
    <!-- Notification area for validation errors -->
    <div class="notification-area" v-if="notification">
      <div 
        :class="['notification', notification.type]"
        @click="clearNotification"
      >
        <span class="notification-message">{{ notification.message }}</span>
        <span class="notification-close">&times;</span>
      </div>
    </div>
    
    <div v-if="selectedFile" class="file-preview">
      <h3>{{ $t('uploader.selectedFile') }}</h3>
      <p>{{ selectedFile.name }} ({{ formatFileSize(selectedFile.size) }})</p>
      <div v-if="isImage" class="image-preview">
        <img :src="previewUrl" :alt="selectedFile.name" />
      </div>
      <div v-else-if="isVideo" class="video-preview">
        <video :src="previewUrl" controls></video>
      </div>
    </div>
  </div>
</template>

<script>
import logger from '../utils/logger';

export default {
  name: 'Uploader',
  props: {
    accept: {
      type: String,
      default: 'image/*,video/*'
    }
  },
  data() {
    return {
      selectedFile: null,
      previewUrl: null,
      dragOver: false,
      notification: null
    }
  },
  created() {
    logger.info('Uploader component created');
  },
  computed: {
    isImage() {
      return this.selectedFile && this.selectedFile.type.startsWith('image/')
    },
    isVideo() {
      return this.selectedFile && this.selectedFile.type.startsWith('video/')
    }
  },
  methods: {
    // Public method to clear the selected file from parent component
    clearSelection() {
      if (this.previewUrl) {
        URL.revokeObjectURL(this.previewUrl);
        this.previewUrl = null;
      }
      this.selectedFile = null;
    },
    
    // Method to show notification
    showNotification(message, type = 'error') {
      this.notification = {
        message,
        type
      };
      
      // Auto-clear notification after 5 seconds
      setTimeout(() => {
        this.clearNotification();
      }, 5000);
    },
    
    // Method to clear notification
    clearNotification() {
      this.notification = null;
    },
    
    handleFileSelect(event) {
      logger.info('File selected via input:', event.target.files[0]?.name);
      const file = event.target.files[0]
      this.processFile(file)
    },
    handleDragOver(event) {
      event.preventDefault()
      this.dragOver = true
      logger.info('Drag over event');
    },
    handleDragLeave() {
      this.dragOver = false
      logger.info('Drag leave event');
    },
    handleDrop(event) {
      event.preventDefault()
      this.dragOver = false
      const file = event.dataTransfer.files[0]
      logger.info('File dropped:', file?.name);
      this.processFile(file)
    },
    async processFile(file) {
      if (!file) {
        logger.warn('No file provided to processFile');
        return
      }
      
      logger.info('Processing file:', file.name, file.size, file.type);
      
      // Clear any existing notification
      this.clearNotification();
      
      // Validate file type
      const validTypes = this.accept.split(',').map(t => t.trim())
      const isValidType = validTypes.some(type => {
        if (type.includes('*')) {
          const baseType = type.replace('/*', '')
          return file.type.startsWith(baseType)
        }
        return file.type === type || file.type === type.replace('image/', 'image/.').replace('video/', 'video/.')
      })
      
      if (!isValidType) {
        logger.warn('Invalid file type:', file.type);
        this.showNotification(this.$t('uploader.invalidType'), 'error');
        return
      }
      
      // Check video duration if it's a video file
      if (file.type.startsWith('video/')) {
        try {
          const duration = await this.getVideoDuration(file);
          if (duration > 15) {
            logger.warn(`Video duration ${duration}s exceeds 15s limit`);
            this.showNotification(this.$t('uploader.videoTooLong', { duration: duration.toFixed(2) }), 'error');
            // Reset the file input to allow selecting the same file again
            if (this.$refs.fileInput) {
              this.$refs.fileInput.value = '';
            }
            return;
          }
        } catch (error) {
          logger.error('Error getting video duration:', error);
          this.showNotification(this.$t('uploader.noDuration'), 'error');
          // Reset the file input to allow selecting the same file again
          if (this.$refs.fileInput) {
            this.$refs.fileInput.value = '';
          }
          return;
        }
      }
      
      this.selectedFile = file
      this.previewUrl = URL.createObjectURL(file)
      
      logger.info('File processed successfully:', file.name);
      
      // Emit event to parent component
      this.$emit('file-selected', file)
    },
    
    getVideoDuration(file) {
      return new Promise((resolve, reject) => {
        const video = document.createElement('video');
        video.preload = 'metadata';
        
        video.onloadedmetadata = () => {
          window.URL.revokeObjectURL(video.src);
          resolve(video.duration);
        };
        
        video.onerror = () => {
          window.URL.revokeObjectURL(video.src);
          logger.error('Error loading video metadata');
          reject(new Error('无法获取视频时长'));
        };
        
        video.src = URL.createObjectURL(file);
      });
    },
    formatFileSize(bytes) {
      if (bytes === 0) return '0 Bytes'
      const k = 1024
      const sizes = ['Bytes', 'KB', 'MB', 'GB']
      const i = Math.floor(Math.log(bytes) / Math.log(k))
      return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
    }
  },
  beforeUnmount() {
    if (this.previewUrl) {
      URL.revokeObjectURL(this.previewUrl)
    }
  }
}
</script>

<style scoped>
.uploader {
  margin: 20px 0;
}

.upload-area {
  border: 2px dashed #ccc;
  border-radius: 8px;
  padding: 40px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.3s;
}

.upload-area:hover {
  border-color: #007bff;
}

.upload-area.drag-over {
  border-color: #007bff;
  background-color: #f0f8ff;
}

.upload-content {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.upload-btn {
  margin-top: 15px;
  padding: 10px 20px;
  background-color: #007bff;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 16px;
}

.upload-btn:hover {
  background-color: #0056b3;
}

.file-preview {
  margin-top: 20px;
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
  text-align: left;
}

.image-preview img {
  max-width: 100%;
  max-height: 300px;
  object-fit: contain;
}

.video-preview video {
  max-width: 100%;
  max-height: 300px;
}

.notification-area {
  margin: 10px 0;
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

/* Responsive Design */
@media screen and (max-width: 768px) {
  .uploader {
    margin: 15px 0;
  }

  .upload-area {
    padding: 25px 15px;
  }

  .upload-content p {
    font-size: 0.9rem;
    margin-bottom: 10px;
  }

  .upload-btn {
    width: 100%;
    padding: 12px 20px;
    font-size: 0.95rem;
  }

  .file-preview {
    padding: 15px;
    margin-top: 15px;
  }

  .file-preview h3 {
    font-size: 1rem;
    margin-bottom: 10px;
  }

  .file-preview p {
    font-size: 0.85rem;
    word-break: break-all;
  }

  .image-preview img,
  .video-preview video {
    max-height: 200px;
  }

  .notification {
    padding: 10px 14px;
    font-size: 13px;
  }
}

@media screen and (max-width: 480px) {
  .upload-area {
    padding: 20px 12px;
  }

  .upload-content p {
    font-size: 0.85rem;
  }

  .upload-btn {
    padding: 10px 16px;
    font-size: 0.9rem;
  }

  .image-preview img,
  .video-preview video {
    max-height: 150px;
  }
}
</style>