<template>
  <div class="history">
    <nav class="navigation">
      <router-link to="/" class="nav-link" active-class="active">首页</router-link>
      <router-link to="/history" class="nav-link" active-class="active">历史记录</router-link>
      <router-link to="/settings" class="nav-link" active-class="active">设置</router-link>
    </nav>
    
    <h2>历史记录</h2>
    <p>查看您的换脸历史记录</p>
    
    <div class="filters">
      <select v-model="filterStatus" @change="applyFilters">
        <option value="">全部状态</option>
        <option value="pending">待处理</option>
        <option value="processing">处理中</option>
        <option value="completed">已完成</option>
        <option value="failed">失败</option>
      </select>
      
      <input 
        type="date" 
        v-model="filterDate" 
        @change="applyFilters"
        placeholder="选择日期"
      />
    </div>
    
    <div v-if="loading" class="loading">加载中...</div>
    
    <div v-else-if="tasks.length === 0" class="no-tasks">
      暂无历史记录
    </div>
    
    <div v-else class="task-list">
      <div 
        v-for="task in tasks" 
        :key="task.id" 
        class="task-item"
        :class="{ 'task-completed': task.status === 'completed', 'task-failed': task.status === 'failed' }"
      >
        <div class="task-info">
          <div class="task-thumbnails">
            <img :src="task.source_url" alt="Source" class="thumbnail source" />
            <span class="arrow">→</span>
            <img :src="task.target_url" alt="Target" class="thumbnail target" />
          </div>
          <div class="task-details">
            <h4>任务 #{{ task.id.substring(0, 8) }}</h4>
            <p>状态: <span class="status" :class="task.status">{{ getStatusText(task.status) }}</span></p>
            <p>创建时间: {{ formatDate(task.created_at) }}</p>
            <p v-if="task.updated_at !== task.created_at">更新时间: {{ formatDate(task.updated_at) }}</p>
          </div>
        </div>
        
        <div class="task-actions">
          <button 
            v-if="task.status === 'completed'" 
            @click="viewResult(task)" 
            class="view-result-btn"
          >
            查看结果
          </button>
          <button 
            v-if="task.status === 'completed'" 
            @click="downloadResult(task)" 
            class="download-btn"
          >
            下载
          </button>
          <button 
            v-if="task.status === 'failed'" 
            @click="retryTask(task)" 
            class="retry-btn"
          >
            重试
          </button>
        </div>
      </div>
    </div>
    
    <div class="pagination" v-if="totalPages > 1">
      <button 
        @click="changePage(currentPage - 1)" 
        :disabled="currentPage === 1"
        class="page-btn"
      >
        上一页
      </button>
      
      <span class="page-info">第 {{ currentPage }} 页，共 {{ totalPages }} 页</span>
      
      <button 
        @click="changePage(currentPage + 1)" 
        :disabled="currentPage === totalPages"
        class="page-btn"
      >
        下一页
      </button>
    </div>
  </div>
</template>

<script>
import { getTaskList } from '../api/index.js'

export default {
  name: 'History',
  data() {
    return {
      tasks: [],
      loading: true,
      filterStatus: '',
      filterDate: '',
      currentPage: 1,
      totalPages: 1,
      pageSize: 10
    }
  },
  async mounted() {
    await this.loadTasks()
  },
  methods: {
    async loadTasks() {
      this.loading = true
      try {
        // In a real implementation, this would call the API
        // For this example, we'll simulate data
        await new Promise(resolve => setTimeout(resolve, 1000))
        
        // Mock data
        this.tasks = [
          {
            id: 'task_123456789',
            source_url: 'https://via.placeholder.com/100x100.png?text=S',
            target_url: 'https://via.placeholder.com/100x100.png?text=T',
            result_url: 'https://via.placeholder.com/200x150.png?text=Result',
            status: 'completed',
            created_at: new Date(Date.now() - 86400000).toISOString(), // Yesterday
            updated_at: new Date(Date.now() - 43200000).toISOString()  // 12 hours ago
          },
          {
            id: 'task_987654321',
            source_url: 'https://via.placeholder.com/100x100.png?text=S',
            target_url: 'https://via.placeholder.com/100x100.png?text=T',
            result_url: null,
            status: 'processing',
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString()
          },
          {
            id: 'task_456789123',
            source_url: 'https://via.placeholder.com/100x100.png?text=S',
            target_url: 'https://via.placeholder.com/100x100.png?text=T',
            result_url: null,
            status: 'failed',
            error_message: '处理超时',
            created_at: new Date(Date.now() - 172800000).toISOString(), // 2 days ago
            updated_at: new Date(Date.now() - 172800000).toISOString()
          }
        ]
        
        // Set pagination info
        this.totalPages = Math.ceil(this.tasks.length / this.pageSize)
      } catch (error) {
        console.error('加载历史记录失败:', error)
        alert('加载历史记录失败')
      } finally {
        this.loading = false
      }
    },
    applyFilters() {
      // In a real implementation, this would apply filters and reload data
      this.currentPage = 1
      this.loadTasks()
    },
    getStatusText(status) {
      const statusMap = {
        pending: '待处理',
        processing: '处理中',
        completed: '已完成',
        failed: '失败'
      }
      return statusMap[status] || status
    },
    formatDate(dateString) {
      const date = new Date(dateString)
      return date.toLocaleString('zh-CN')
    },
    viewResult(task) {
      // In a real implementation, this would open the result in a modal or new page
      alert(`查看任务 ${task.id} 的结果`)
    },
    downloadResult(task) {
      // In a real implementation, this would trigger a file download
      alert(`下载任务 ${task.id} 的结果`)
    },
    retryTask(task) {
      // In a real implementation, this would retry the failed task
      alert(`重试任务 ${task.id}`)
    },
    changePage(page) {
      if (page >= 1 && page <= this.totalPages) {
        this.currentPage = page
        this.loadTasks()
      }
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
}

.filters select, .filters input {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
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

.thumbnail {
  width: 60px;
  height: 60px;
  object-fit: cover;
  border-radius: 4px;
  border: 1px solid #ddd;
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

.status.failed {
  background-color: #dc3545;
  color: white;
}

.task-actions {
  display: flex;
  gap: 10px;
}

.view-result-btn, .download-btn, .retry-btn {
  padding: 6px 12px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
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

.view-result-btn:hover, .download-btn:hover, .retry-btn:hover {
  opacity: 0.9;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 15px;
  margin-top: 30px;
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

.page-info {
  color: #666;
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