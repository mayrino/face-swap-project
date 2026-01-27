<template>
  <div class="uploader">
    <div class="upload-area" @dragover="handleDragOver" @drop="handleDrop" @dragleave="handleDragLeave">
      <div class="upload-content">
        <p>拖拽文件到此处或点击上传</p>
        <input 
          type="file" 
          ref="fileInput" 
          @change="handleFileSelect" 
          style="display: none" 
          :accept="accept"
        />
        <button @click="$refs.fileInput.click()" class="upload-btn">选择文件</button>
      </div>
    </div>
    
    <div v-if="selectedFile" class="file-preview">
      <h3>已选择文件</h3>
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
      dragOver: false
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
        alert('不支持的文件类型')
        return
      }
      
      // Check video duration if it's a video file
      if (file.type.startsWith('video/')) {
        const duration = await this.getVideoDuration(file);
        if (duration > 15) {
          logger.warn(`Video duration ${duration}s exceeds 15s limit`);
          alert(`视频时长 (${duration.toFixed(2)}秒) 超过了15秒的最大限制。请使用视频编辑软件将长视频剪辑成15秒的片段。`);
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
          reject(new Error('Could not get video duration'));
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
</style>