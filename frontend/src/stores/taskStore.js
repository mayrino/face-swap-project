import { defineStore } from 'pinia'
import logger from '../utils/logger';

export const useTaskStore = defineStore('task', {
  state: () => ({
    tasks: [],
    currentTask: null,
    taskHistory: []
  }),
  
  getters: {
    completedTasks: (state) => state.tasks.filter(task => task.status === 'completed'),
    pendingTasks: (state) => state.tasks.filter(task => task.status === 'pending'),
    processingTasks: (state) => state.tasks.filter(task => task.status === 'processing'),
    failedTasks: (state) => state.tasks.filter(task => task.status === 'failed'),
    taskCount: (state) => state.tasks.length,
    completedCount: (state) => state.completedTasks.length
  },
  
  actions: {
    // 添加新任务
    addTask(task) {
      logger.info('Adding new task:', task.id);
      this.tasks.push(task)
    },
    
    // 更新任务状态
    updateTask(taskId, updates) {
      logger.info('Updating task:', taskId, updates);
      const task = this.tasks.find(t => t.id === taskId)
      if (task) {
        Object.assign(task, updates)
      }
    },
    
    // 设置当前任务
    setCurrentTask(task) {
      logger.info('Setting current task:', task?.id);
      this.currentTask = task
    },
    
    // 清除当前任务
    clearCurrentTask() {
      logger.info('Clearing current task');
      this.currentTask = null
    },
    
    // 添加到历史记录
    addToHistory(task) {
      logger.info('Adding task to history:', task.id);
      this.taskHistory.unshift(task)
    },
    
    // 批量更新任务
    updateTasks(updates) {
      logger.info('Updating multiple tasks:', updates.length);
      updates.forEach(update => {
        this.updateTask(update.id, update.updates)
      })
    },
    
    // 从历史记录中移除旧任务（保留最近的n个）
    cleanupHistory(keepCount = 50) {
      logger.info('Cleaning up task history, keeping:', keepCount);
      if (this.taskHistory.length > keepCount) {
        this.taskHistory = this.taskHistory.slice(0, keepCount)
      }
    },
    
    // 重置store状态
    reset() {
      logger.info('Resetting task store');
      this.tasks = []
      this.currentTask = null
      this.taskHistory = []
    }
  }
})