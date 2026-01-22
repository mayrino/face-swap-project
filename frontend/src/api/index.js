// API接口封装
import logger from '../utils/logger';

const API_BASE_URL = window.location.hostname === 'localhost' ? 'http://localhost:8000/api/v1' : '/api/v1'

// 通用请求方法
async function request(url, options = {}) {
  logger.info('API Request:', `${API_BASE_URL}${url}`, options);
  
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers
    },
    ...options
  }

  // 如果有token，在请求头中加入
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${API_BASE_URL}${url}`, config)

  if (!response.ok) {
    logger.error('API Request Failed:', `${API_BASE_URL}${url}`, response.status);
    throw new Error(`HTTP error! status: ${response.status}`)
  }
  
  const data = await response.json();
  logger.info('API Response:', `${API_BASE_URL}${url}`, data);
  
  return data;
}

// 上传文件
export async function uploadFile(file) {
  logger.info('Uploading file:', file.name, file.size, file.type);
  
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE_URL}/upload/`, {
    method: 'POST',
    body: formData
  })

  if (!response.ok) {
    logger.error('Upload failed:', response.status);
    throw new Error(`HTTP error! status: ${response.status}`)
  }
  
  const data = await response.json();
  logger.info('Upload successful:', data);
  
  return data;
}

// 创建换脸任务
export async function submitTask(sourceUrl, targetUrl) {
  logger.info('Submitting task:', { sourceUrl, targetUrl });
  
  const result = await request('/tasks/', {
    method: 'POST',
    body: JSON.stringify({
      source_url: sourceUrl,
      target_url: targetUrl
    })
  });
  
  logger.info('Task submitted successfully:', result);
  
  return result;
}

// 获取任务列表
export async function getTaskList(params = {}) {
  let queryString = ''
  if (params.status) {
    queryString += `status=${params.status}&`
  }
  if (params.page) {
    queryString += `page=${params.page}&`
  }
  if (params.limit) {
    queryString += `limit=${params.limit}&`
  }
  
  // 移除最后的 &
  queryString = queryString ? '?' + queryString.slice(0, -1) : ''
  
  return request(`/tasks/${queryString}`)
}

// 获取任务详情
export async function getTaskDetail(taskId) {
  logger.info('Fetching task detail:', taskId);
  
  const result = await request(`/tasks/${taskId}`);
  
  logger.info('Task detail fetched:', result);
  
  return result;
}

// 获取任务状态
export async function getTaskStatus(taskId) {
  logger.info('Fetching task status:', taskId);
  
  const result = await request(`/tasks/${taskId}`);
  
  logger.info('Task status fetched:', result);
  
  return result;
}

// 重新提交失败的任务
export async function retryTask(taskId) {
  return request(`/tasks/${taskId}/retry`, {
    method: 'POST'
  })
}

// 删除任务
export async function deleteTask(taskId) {
  return request(`/tasks/${taskId}`, {
    method: 'DELETE'
  })
}

// 用户登录
export async function login(credentials) {
  return request('/auth/login', {
    method: 'POST',
    body: JSON.stringify(credentials)
  })
}

// 用户注册
export async function register(userData) {
  return request('/auth/register', {
    method: 'POST',
    body: JSON.stringify(userData)
  })
}

// 获取用户信息
export async function getUserInfo() {
  return request('/users/me')
}