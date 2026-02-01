<template>
  <div class="history">
    <nav class="navigation">
      <router-link to="/" class="nav-link" active-class="active">{{ $t('common.home') }}</router-link>
      <router-link to="/history" class="nav-link" active-class="active">{{ $t('common.history') }}</router-link>
      <router-link to="/settings" class="nav-link" active-class="active">{{ $t('common.settings') }}</router-link>
    </nav>
    
    <h2>{{ $t('history.title') }}</h2>
    <p>{{ $t('history.subtitle') }}</p>
    
    <div class="filters">
      <select v-model="filterStatus" @change="applyFilters">
        <option value="">{{ $t('history.filters.all') }}</option>
        <option value="pending">{{ $t('history.filters.pending') }}</option>
        <option value="processing">{{ $t('history.filters.processing') }}</option>
        <option value="completed">{{ $t('history.filters.completed') }}</option>
        <option value="failed">{{ $t('history.filters.failed') }}</option>
        <option value="cancelled">{{ $t('history.filters.cancelled') }}</option>
      </select>
      
      <div class="date-range">
        <label>{{ $t('history.filters.from') }}</label>
        <input 
          type="date" 
          v-model="filterStartDate" 
          @change="applyFilters"
        />
        <label>{{ $t('history.filters.to') }}</label>
        <input 
          type="date" 
          v-model="filterEndDate" 
          @change="applyFilters"
        />
      </div>
    </div>
    
    <div v-if="loading" class="loading">{{ $t('history.loading') }}</div>
    
    <div v-else-if="tasks.length === 0" class="no-tasks">
      {{ $t('history.noHistory') }}
    </div>
    
    <div v-else class="task-list">
      <div 
        v-for="task in tasks" 
        :key="task.id" 
        class="task-item"
        :class="{ 
          'task-completed': task.status === 'completed', 
          'task-failed': task.status === 'failed',
          'task-cancelled': task.status === 'cancelled'
        }"
      >
        <div class="task-info">
          <div class="task-thumbnails">
            <div class="thumbnail-container" @mouseenter="showPreview($event, task.source_url)" @mouseleave="hidePreview">
              <img :src="task.source_url" :alt="$t('history.previewAlt')" class="thumbnail source" />
            </div>
            <span class="arrow">→</span>
            <div class="thumbnail-container" @mouseenter="showPreview($event, getTargetDisplayUrl(task), task.target_url)" @mouseleave="hidePreview">
              <img :src="getTargetDisplayUrl(task)" :alt="$t('history.previewAlt')" class="thumbnail target" />
            </div>
            <template v-if="task.status === 'completed' && task.result_url">
              <span class="arrow">=</span>
              <div class="thumbnail-container" @mouseenter="showPreview($event, getResultDisplayUrl(task), task.result_url)" @mouseleave="hidePreview">
                <img :src="getResultDisplayUrl(task)" :alt="$t('history.previewAlt')" class="thumbnail result" />
              </div>
            </template>
          </div>
          <div class="task-details">
            <h4>{{ $t('history.taskID') }}{{ task.id.substring(0, 8) }}</h4>
            <p>{{ $t('common.status', { status: '' }) }} <span class="status" :class="task.status">{{ getStatusText(task.status) }}</span></p>
            <p>{{ $t('history.createdAt') }} {{ formatDate(task.created_at) }}</p>
            <p v-if="task.updated_at !== task.created_at">{{ $t('history.updatedAt') }} {{ formatDate(task.updated_at) }}</p>
            <p v-if="task.error_message" class="error-message">{{ $t('history.errorMessage', { error: task.error_message }) }}</p>
          </div>
        </div>
        
        <div class="task-actions">
          <button 
            v-if="task.status === 'pending'" 
            @click="executeTask(task)" 
            class="execute-btn"
            :disabled="executingTasks[task.id]"
          >
            {{ executingTasks[task.id] ? $t('history.actions.executing') : $t('history.actions.execute') }}
          </button>
          <button 
            v-if="task.status === 'completed'" 
            @click="viewResult(task)" 
            class="view-result-btn"
          >
            {{ $t('history.actions.viewResult') }}
          </button>
          <button 
            v-if="task.status === 'completed'" 
            @click="downloadResult(task)" 
            class="download-btn"
          >
            {{ $t('history.actions.download') }}
          </button>
          <button 
            v-if="task.status === 'failed' || task.status === 'cancelled'" 
            @click="retryTask(task)" 
            class="retry-btn"
            :disabled="retryingTasks[task.id]"
          >
            {{ retryingTasks[task.id] ? $t('history.actions.retrying') : $t('history.actions.retry') }}
          </button>
        </div>
      </div>
    </div>
    
    <div class="pagination" v-if="totalPages > 1">
      <button 
        @click="changePage(1)" 
        :disabled="currentPage === 1"
        class="page-btn"
      >
        {{ $t('history.pagination.first') }}
      </button>
      <button 
        @click="changePage(currentPage - 1)" 
        :disabled="currentPage === 1"
        class="page-btn"
      >
        {{ $t('history.pagination.prev') }}
      </button>
      
      <span class="page-info">{{ $t('history.pagination.info', { current: currentPage, total: totalPages, count: totalItems }) }}</span>
      
      <button 
        @click="changePage(currentPage + 1)" 
        :disabled="currentPage === totalPages"
        class="page-btn"
      >
        {{ $t('history.pagination.next') }}
      </button>
      <button 
        @click="changePage(totalPages)" 
        :disabled="currentPage === totalPages"
        class="page-btn"
      >
        {{ $t('history.pagination.last') }}
      </button>
    </div>

    <!-- Media Preview Modal (supports both image and video) -->
    <div 
      v-if="previewMedia" 
      class="image-preview-modal"
      :style="{ top: previewPosition.top + 'px', left: previewPosition.left + 'px' }"
    >
      <video v-if="previewIsVideo" :src="previewMedia" autoplay muted loop class="preview-video" />
      <img v-else :src="previewMedia" :alt="$t('history.previewAlt')" />
    </div>

    <!-- Result View Modal -->
    <div v-if="showResultModal" class="result-modal-overlay" @click="closeResultModal">
      <div class="result-modal" @click.stop>
        <button class="close-btn" @click="closeResultModal">&times;</button>
        <div class="result-content">
          <video v-if="isResultVideo" :src="currentResultUrl" controls autoplay class="result-media"></video>
          <img v-else :src="currentResultUrl" :alt="$t('home.resultTitle')" class="result-media" />
        </div>
        <div class="result-actions">
          <button @click="downloadCurrentResult" class="download-btn">{{ $t('common.download') }}</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { getTaskList, retryTask as apiRetryTask, executeTask as apiExecuteTask } from '../api/index.js'

export default {
  name: 'History',
  data() {
    return {
      tasks: [],
      loading: true,
      filterStatus: '',
      filterStartDate: '',
      filterEndDate: '',
      currentPage: 1,
      totalPages: 1,
      totalItems: 0,
      pageSize: 10,
      retryingTasks: {},
      executingTasks: {},
      previewMedia: null,
      previewIsVideo: false,
      previewPosition: { top: 0, left: 0 },
      showResultModal: false,
      currentResultUrl: '',
      isResultVideo: false,
      eventSource: null
    }
  },
  async mounted() {
    await this.loadTasks()
    this.connectSSE()
  },
  beforeUnmount() {
    this.disconnectSSE()
  },
  methods: {
    connectSSE() {
      // Connect to SSE endpoint for real-time updates
      const baseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
      const sseUrl = baseUrl.endsWith('/api/v1') ? `${baseUrl}/sse/history` : `${baseUrl}/api/v1/sse/history`
      this.eventSource = new EventSource(sseUrl)
      
      this.eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (data.type === 'task_update') {
            this.handleTaskUpdate(data.data)
          }
        } catch (e) {
          console.error('SSE parse error:', e)
        }
      }
      
      this.eventSource.onerror = (error) => {
        console.error('SSE connection error:', error)
        // Reconnect after 5 seconds
        setTimeout(() => {
          if (this.eventSource) {
            this.disconnectSSE()
            this.connectSSE()
          }
        }, 5000)
      }
    },
    disconnectSSE() {
      if (this.eventSource) {
        this.eventSource.close()
        this.eventSource = null
      }
    },
    handleTaskUpdate(updateData) {
      const taskId = updateData.task_id
      if (!taskId) return
      
      // Find and update the task in our list
      const taskIndex = this.tasks.findIndex(t => t.id === taskId)
      
      if (taskIndex !== -1) {
        // Update existing task
        const task = this.tasks[taskIndex]
        if (updateData.status) {
          task.status = updateData.status
        }
        if (updateData.result_url) {
          task.result_url = updateData.result_url
        }
        if (updateData.message && updateData.status === 'failed') {
          task.error_message = updateData.message
        }
        // Force reactivity update
        this.tasks = [...this.tasks]
        
        // When task completes or fails, reload to get full updated data
        if (updateData.status === 'completed' || updateData.status === 'failed') {
          this.loadTasks()
        }
      } else if (updateData.status === 'pending' || updateData.status === 'processing') {
        // New task - reload the list to get full task data
        this.loadTasks()
      }
    },
    async loadTasks() {
      this.loading = true
      try {
        const response = await getTaskList({
          status: this.filterStatus,
          page: this.currentPage,
          limit: this.pageSize,
          start_date: this.filterStartDate || undefined,
          end_date: this.filterEndDate || undefined
        });
            
        // The API now returns { tasks: [], total: number, page: number, limit: number, total_pages: number }
        this.tasks = response.tasks || [];
        this.totalItems = response.total || 0;
        this.totalPages = response.total_pages || 1;
        this.currentPage = response.page || 1;
      } catch (error) {
        console.error('加载历史记录失败:', error)
        alert('加载历史记录失败: ' + (error.message || '未知错误'))
      } finally {
        this.loading = false
      }
    },
    applyFilters() {
      this.currentPage = 1
      this.loadTasks()
    },
    getStatusText(status) {
      return this.$t(`history.filters.${status}`) || status
    },
    formatDate(dateString) {
      if (!dateString) return ''
      // Parse the date and convert to Asia/Shanghai timezone (UTC+8)
      const date = new Date(dateString)
      const locale = this.$i18n.locale === 'zh' ? 'zh-CN' : 'en-US'
      return date.toLocaleString(locale, { 
        timeZone: 'Asia/Shanghai',
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
        hour12: false
      })
    },
    getTargetDisplayUrl(task) {
      // Use thumbnail for video targets
      return task.target_thumbnail_url || task.target_url
    },
    getResultDisplayUrl(task) {
      // Use thumbnail for video results
      return task.result_thumbnail_url || task.result_url
    },
    isVideoUrl(url) {
      if (!url) return false
      const videoExtensions = ['.mp4', '.avi', '.mov', '.mpg', '.mpeg', '.wmv', '.flv', '.webm']
      const lowerUrl = url.toLowerCase()
      return videoExtensions.some(ext => lowerUrl.includes(ext))
    },
    viewResult(task) {
      this.currentResultUrl = task.result_url
      this.isResultVideo = this.isVideoUrl(task.result_url)
      this.showResultModal = true
    },
    closeResultModal() {
      this.showResultModal = false
      this.currentResultUrl = ''
    },
    async downloadResult(task) {
      try {
        const response = await fetch(task.result_url)
        const blob = await response.blob()
        const url = window.URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        
        // Determine file extension from URL
        const urlPath = new URL(task.result_url).pathname
        const extension = urlPath.split('.').pop() || 'jpg'
        link.download = `result_${task.id.substring(0, 8)}.${extension}`
        
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
      } catch (error) {
        console.error('下载失败:', error)
        alert(this.$t('home.notifications.taskFailed', { error: error.message || 'Unknown' }))
      }
    },
    downloadCurrentResult() {
      if (this.currentResultUrl) {
        // Find the current task and download
        const task = this.tasks.find(t => t.result_url === this.currentResultUrl)
        if (task) {
          this.downloadResult(task)
        }
      }
    },
    async retryTask(task) {
      this.retryingTasks[task.id] = true
      try {
        await apiRetryTask(task.id)
        // Update local task status - the same task is being retried
        task.status = 'processing'
        task.error_message = null
        task.result_url = null
        task.result_thumbnail_url = null
        this.tasks = [...this.tasks]
      } catch (error) {
        console.error('重试失败:', error)
        alert('重试失败: ' + (error.message || '未知错误'))
      } finally {
        this.retryingTasks[task.id] = false
      }
    },
    async executeTask(task) {
      this.executingTasks[task.id] = true
      try {
        await apiExecuteTask(task.id)
        // Update local task status - SSE will handle further updates
        task.status = 'processing'
        this.tasks = [...this.tasks]
      } catch (error) {
        console.error('执行失败:', error)
        alert('执行失败: ' + (error.message || '未知错误'))
      } finally {
        this.executingTasks[task.id] = false
      }
    },
    changePage(page) {
      if (page >= 1 && page <= this.totalPages) {
        this.currentPage = page
        this.loadTasks()
      }
    },
    showPreview(event, mediaUrl, originalUrl = null) {
      if (!mediaUrl) return
      
      // For video results, use the original video URL (not thumbnail)
      const urlToShow = originalUrl || mediaUrl
      this.previewMedia = urlToShow
      this.previewIsVideo = this.isVideoUrl(urlToShow)
      
      const rect = event.target.getBoundingClientRect()
      const viewportWidth = window.innerWidth
      const viewportHeight = window.innerHeight
      
      // Preview modal dimensions (max-width: 400px, max-height: 400px + padding)
      const previewWidth = 420
      const previewHeight = 420
      const margin = 10
      
      // Calculate available space in each direction
      const spaceRight = viewportWidth - rect.right
      const spaceLeft = rect.left
      const spaceBottom = viewportHeight - rect.bottom
      const spaceTop = rect.top
      
      let top, left
      
      // Determine horizontal position
      if (spaceRight >= previewWidth + margin) {
        // Enough space on the right
        left = rect.right + margin
      } else if (spaceLeft >= previewWidth + margin) {
        // Enough space on the left
        left = rect.left - previewWidth - margin
      } else {
        // Not enough space on either side, center it horizontally
        left = Math.max(margin, (viewportWidth - previewWidth) / 2)
      }
      
      // Determine vertical position
      if (spaceBottom >= previewHeight + margin) {
        // Enough space below - position at bottom-left of thumbnail
        top = rect.bottom + margin
      } else if (spaceTop >= previewHeight + margin) {
        // Enough space above - position at top-right of thumbnail
        top = rect.top - previewHeight - margin
      } else {
        // Not enough space above or below, center it vertically
        top = Math.max(margin, (viewportHeight - previewHeight) / 2)
      }
      
      // Ensure the preview stays within viewport bounds
      left = Math.max(margin, Math.min(left, viewportWidth - previewWidth - margin))
      top = Math.max(margin, Math.min(top, viewportHeight - previewHeight - margin))
      
      // Use fixed positioning (no scroll offset needed for position: fixed)
      this.previewPosition = {
        top: top,
        left: left
      }
    },
    hidePreview() {
      this.previewMedia = null
      this.previewIsVideo = false
    }
  }
}
</script>

<style scoped>
.history {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;
}

.filters {
  display: flex;
  gap: 15px;
  margin-bottom: 20px;
  flex-wrap: wrap;
  align-items: center;
}

.filters select, .filters input {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.date-range {
  display: flex;
  align-items: center;
  gap: 8px;
}

.date-range label {
  color: #666;
  font-size: 14px;
}

.date-range input[type="date"] {
  padding: 6px 10px;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 14px;
}

.loading {
  text-align: center;
  padding: 40px;
  font-size: 18px;
  color: #666;
}

.no-tasks {
  text-align: center;
  padding: 40px;
  color: #999;
  font-style: italic;
}

.task-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.task-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  border: 1px solid #eee;
  border-radius: 8px;
  background-color: #fafafa;
}

.task-item.task-completed {
  border-left: 4px solid #28a745;
}

.task-item.task-failed {
  border-left: 4px solid #dc3545;
}

.task-item.task-cancelled {
  border-left: 4px solid #6c757d;
}

.task-info {
  display: flex;
  gap: 20px;
  align-items: center;
  flex: 1;
}

.task-thumbnails {
  display: flex;
  align-items: center;
  gap: 10px;
}

.thumbnail-container {
  position: relative;
  cursor: pointer;
}

.thumbnail {
  width: 60px;
  height: 60px;
  object-fit: cover;
  border-radius: 4px;
  border: 1px solid #ddd;
  transition: transform 0.2s, box-shadow 0.2s;
}

.thumbnail:hover {
  transform: scale(1.05);
  box-shadow: 0 2px 8px rgba(0,0,0,0.2);
}

.thumbnail.result {
  border-color: #28a745;
}

.arrow {
  font-size: 20px;
  color: #007bff;
}

.task-details {
  text-align: left;
}

.task-details h4 {
  margin: 0 0 5px 0;
}

.task-details p {
  margin: 3px 0;
  font-size: 13px;
}

.error-message {
  color: #dc3545;
  font-size: 12px !important;
}

.status {
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: bold;
}

.status.pending {
  background-color: #ffc107;
  color: #212529;
}

.status.processing {
  background-color: #17a2b8;
  color: white;
}

.status.completed {
  background-color: #28a745;
  color: white;
}

.status.cancelled {
  background-color: #6c757d;
  color: white;
}

.status.failed {
  background-color: #dc3545;
  color: white;
}

.task-actions {
  display: flex;
  gap: 10px;
}

.view-result-btn, .download-btn, .retry-btn, .execute-btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
}

.execute-btn {
  background-color: #17a2b8;
  color: white;
}

.execute-btn:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}

.view-result-btn {
  background-color: #007bff;
  color: white;
}

.download-btn {
  background-color: #28a745;
  color: white;
}

.retry-btn {
  background-color: #ffc107;
  color: #212529;
}

.retry-btn:disabled {
  background-color: #ccc;
  cursor: not-allowed;
}

.view-result-btn:hover, .download-btn:hover, .retry-btn:hover:not(:disabled), .execute-btn:hover:not(:disabled) {
  opacity: 0.9;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 10px;
  margin-top: 30px;
  flex-wrap: wrap;
}

.page-btn {
  padding: 8px 15px;
  border: 1px solid #ddd;
  background-color: white;
  border-radius: 4px;
  cursor: pointer;
}

.page-btn:disabled {
  background-color: #f5f5f5;
  color: #aaa;
  cursor: not-allowed;
}

.page-btn:hover:not(:disabled) {
  background-color: #007bff;
  color: white;
  border-color: #007bff;
}

.page-info {
  color: #666;
  padding: 0 10px;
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

/* Image Preview Modal */
.image-preview-modal {
  position: fixed;
  z-index: 1000;
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0,0,0,0.3);
  padding: 10px;
  max-width: 400px;
  max-height: 400px;
  pointer-events: none;
}

.image-preview-modal img {
  max-width: 100%;
  max-height: 380px;
  object-fit: contain;
  border-radius: 4px;
}

.image-preview-modal .preview-video {
  max-width: 100%;
  max-height: 380px;
  object-fit: contain;
  border-radius: 4px;
}

/* Result View Modal */
.result-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(0,0,0,0.8);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 2000;
}

.result-modal {
  background: white;
  border-radius: 12px;
  padding: 20px;
  max-width: 90vw;
  max-height: 90vh;
  position: relative;
  display: flex;
  flex-direction: column;
}

.close-btn {
  position: absolute;
  top: 10px;
  right: 15px;
  background: none;
  border: none;
  font-size: 28px;
  cursor: pointer;
  color: #666;
  z-index: 1;
}

.close-btn:hover {
  color: #333;
}

.result-content {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  overflow: hidden;
}

.result-media {
  max-width: 80vw;
  max-height: 70vh;
  object-fit: contain;
  border-radius: 8px;
}

.result-actions {
  display: flex;
  justify-content: center;
  margin-top: 15px;
  gap: 10px;
}

.result-actions .download-btn {
  padding: 10px 30px;
  font-size: 16px;
}

/* Responsive Design */
@media screen and (max-width: 768px) {
  .history {
    padding: 15px;
  }

  .history h2 {
    font-size: 1.5rem;
  }

  .history p {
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

  .filters {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
  }

  .filters select {
    width: 100%;
  }

  .date-range {
    flex-wrap: wrap;
    justify-content: flex-start;
  }

  .date-range label {
    min-width: 40px;
  }

  .date-range input[type="date"] {
    flex: 1;
    min-width: 120px;
  }

  .task-item {
    flex-direction: column;
    align-items: flex-start;
    gap: 15px;
    padding: 12px;
  }

  .task-info {
    flex-direction: column;
    align-items: flex-start;
    gap: 12px;
    width: 100%;
  }

  .task-thumbnails {
    justify-content: flex-start;
    flex-wrap: wrap;
    width: 100%;
  }

  .thumbnail {
    width: 50px;
    height: 50px;
  }

  .arrow {
    font-size: 16px;
  }

  .task-details {
    width: 100%;
  }

  .task-details h4 {
    font-size: 0.95rem;
  }

  .task-details p {
    font-size: 12px;
  }

  .task-actions {
    width: 100%;
    justify-content: flex-start;
    flex-wrap: wrap;
  }

  .view-result-btn,
  .download-btn,
  .retry-btn,
  .execute-btn {
    flex: 1;
    min-width: 80px;
    text-align: center;
    padding: 8px 10px;
    font-size: 13px;
  }

  .pagination {
    flex-wrap: wrap;
    gap: 8px;
  }

  .page-btn {
    padding: 6px 10px;
    font-size: 0.85rem;
  }

  .page-info {
    width: 100%;
    text-align: center;
    order: -1;
    padding: 5px 0;
    font-size: 0.85rem;
  }

  .image-preview-modal {
    max-width: 85vw;
    max-height: 85vw;
  }

  .image-preview-modal img,
  .image-preview-modal .preview-video {
    max-height: 80vw;
  }

  .result-modal {
    padding: 15px;
    max-width: 95vw;
    max-height: 95vh;
  }

  .result-media {
    max-width: 90vw;
    max-height: 60vh;
  }

  .close-btn {
    top: 5px;
    right: 10px;
    font-size: 24px;
  }
}

@media screen and (max-width: 480px) {
  .history {
    padding: 10px;
  }

  .history h2 {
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

  .thumbnail {
    width: 45px;
    height: 45px;
  }

  .arrow {
    font-size: 14px;
  }

  .task-actions {
    flex-direction: column;
  }

  .view-result-btn,
  .download-btn,
  .retry-btn,
  .execute-btn {
    width: 100%;
  }

  .page-btn {
    padding: 5px 8px;
    font-size: 0.8rem;
  }
}
</style>
