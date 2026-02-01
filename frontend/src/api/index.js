// API接口封装
import logger from '../utils/logger';

const API_BASE_URL = window.location.hostname === 'localhost' ? 'http://localhost:8000/api/v1' : '/api/v1'

// 通用请求方法
async function request(url, options = {}) {
  logger.info('API Request:', `${API_BASE_URL}${url}`, options);
  
  const config = {
    headers: {
      'Content-Type': 'application/json',
      'Accept-Language': localStorage.getItem('language') || navigator.language,
      ...options.headers
    },
    ...options
  }

  // 如果有token，在请求头中加入
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  try {
    const response = await fetch(`${API_BASE_URL}${url}`, config)

    if (!response.ok) {
      logger.error('API Request Failed:', `${API_BASE_URL}${url}`, response.status);
      
      // Try to get error details from response
      let errorMessage = `HTTP 错误！状态码: ${response.status}`;
      try {
        const errorData = await response.json();
        if (errorData.detail) {
          errorMessage = errorData.detail;
        }
      } catch (e) {
        // If we can't parse the error, use the default message
      }
      
      throw new Error(errorMessage);
    }
    
    const data = await response.json();
    logger.info('API Response:', `${API_BASE_URL}${url}`, data);
    
    return data;
  } catch (error) {
    logger.error('Network error in API request:', error);
    
    // Handle network errors
    if (error instanceof TypeError && error.message.includes('fetch')) {
      throw new Error('网络连接失败，请检查网络连接');
    }
    
    throw error;
  }
}

// 上传文件
export async function uploadFile(file) {
  logger.info('Uploading file:', file.name, file.size, file.type);
  
  const formData = new FormData()
  formData.append('file', file)

  try {
    const response = await fetch(`${API_BASE_URL}/upload/`, {
      method: 'POST',
      headers: {
        'Accept-Language': localStorage.getItem('language') || navigator.language,
      },
      body: formData
    });

    if (!response.ok) {
      logger.error('Upload failed:', response.status);
      
      // Try to get error details from response
      let errorMessage = `HTTP 错误！状态码: ${response.status}`;
      try {
        const errorData = await response.json();
        if (errorData.detail) {
          errorMessage = errorData.detail;
        }
      } catch (e) {
        // If we can't parse the error, use the default message
      }
      
      throw new Error(errorMessage);
    }
    
    const data = await response.json();
    logger.info('Upload successful:', data);
    
    return data;
  } catch (error) {
    logger.error('Upload error:', error);
    if (error.message.includes('No faces detected in the uploaded image')) {
      throw new Error('上传的图片中未检测到人脸，请上传包含人脸的图片');
    } else if (error.message.includes('Could not decode the uploaded image')) {
      throw new Error('无法解码上传的图片，请检查文件格式');
    } else if (error.message.includes('exceeds the maximum allowed length')) {
      throw new Error(error.message);
    } else {
      throw error;
    }
  }
}

// 创建换脸任务
export async function submitTask(sourceUrl, targetUrl, settings = {}) {
  logger.info('Submitting task:', { sourceUrl, targetUrl, settings });
  
  try {
    const result = await request('/tasks/', {
      method: 'POST',
      body: JSON.stringify({
        source_url: sourceUrl,
        target_url: targetUrl,
        swap_intensity: settings.swapIntensity || 80,
        quality: settings.quality || 'medium',
        detection_threshold: settings.detectionThreshold || 0.5,
        gpu_acceleration: settings.gpuAcceleration !== false,
        enable_face_enhancement: settings.enableFaceEnhancement !== false,
        preserve_original_colors: settings.preserveOriginalColors || false,
        timeout: settings.timeout || 300
      })
    });
    
    logger.info('Task submitted successfully:', result);
    
    return result;
  } catch (error) {
    logger.error('Task submission error:', error);
    
    // Check for specific face detection errors
    if (error.message.includes("No faces detected in source image")) {
      throw new Error('源图片中未检测到人脸，请上传包含人脸的源图片');
    } else if (error.message.includes("No faces detected in target image")) {
      throw new Error('目标图片中未检测到人脸，请上传包含人脸的目标图片');
    } else if (error.message.includes("No faces detected in source")) {
      throw new Error('源文件中未检测到人脸，请上传包含人脸的源文件');
    } else if (error.message.includes("No faces detected in target")) {
      throw new Error('目标文件中未检测到人脸，请上传包含人脸的目标文件');
    } else if (error.message.includes('exceeds the maximum allowed length')) {
      throw new Error(error.message);
    } else {
      throw error;
    }
  }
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
  if (params.start_date) {
    queryString += `start_date=${params.start_date}&`
  }
  if (params.end_date) {
    queryString += `end_date=${params.end_date}&`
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

// 执行待处理的任务
export async function executeTask(taskId) {
  return request(`/tasks/${taskId}/execute`, {
    method: 'POST'
  })
}

// 取消任务
export async function cancelTask(taskId) {
  return request(`/tasks/${taskId}/cancel`, {
    method: 'PUT'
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

// 获取用户设置
export async function getSettings() {
  return request('/settings/')
}

// 保存用户设置
export async function saveSettings(settings) {
  return request('/settings/', {
    method: 'PUT',
    body: JSON.stringify(settings)
  })
}

// 重置用户设置
export async function resetSettings() {
  return request('/settings/', {
    method: 'DELETE'
  })
}