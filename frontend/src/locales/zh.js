export default {
  common: {
    home: '首页',
    history: '历史记录',
    settings: '设置',
    title: 'AI 智能换脸',
    processing: '处理中...',
    cancel: '取消',
    success: '成功',
    error: '错误',
    warning: '警告',
    status: '状态: {status}',
    download: '下载',
    preview: '预览'
  },
  home: {
    subtitle: '上传源图片和目标图片/视频，体验AI换脸功能',
    sourceTitle: '源图片',
    targetTitle: '目标图片/视频',
    resultTitle: '换脸结果',
    resultPlaceholder: '处理结果如下',
    waitingResult: '等待处理结果...',
    startSwap: '开始换脸',
    processingModalTitle: '换脸处理中',
    notifications: {
      selectFiles: '请选择源图片和目标图片/视频',
      uploadSource: '上传源文件中...',
      uploadTarget: '上传目标文件中...',
      submitTask: '提交任务中...',
      taskCancelled: '任务已取消',
      taskFailed: '任务失败: {error}',
      downloadStarted: '下载已开始',
      previewOpened: '预览已打开',
      noTaskToCancel: '无任务可取消',
      cancelRequestSent: '任务取消请求已发送',
      cancelling: '取消中...',
      previewNotAvailable: '暂无结果可预览',
      downloadNotAvailable: '暂无结果可下载'
    },
    status: {
      pending: '等待中',
      processing: '处理中',
      completed: '已完成',
      failed: '失败',
      error: '错误',
      cancelled: '已取消',
      validating: '验证中'
    }
  },
  history: {
    title: '历史记录',
    subtitle: '查看您的换脸历史记录',
    filters: {
      all: '全部状态',
      pending: '待处理',
      processing: '处理中',
      completed: '已完成',
      failed: '失败',
      cancelled: '已取消',
      from: '从:',
      to: '到:'
    },
    loading: '加载中...',
    noHistory: '暂无历史记录',
    taskID: '任务编号 #',
    createdAt: '创建时间:',
    updatedAt: '更新时间:',
    errorMessage: '错误: {error}',
    actions: {
      execute: '执行',
      executing: '执行中...',
      viewResult: '查看结果',
      download: '下载',
      retry: '重试',
      retrying: '重试中...'
    },
    pagination: {
      first: '首页',
      last: '末页',
      prev: '上一页',
      next: '下一页',
      info: '第 {current} 页，共 {total} 页 (共 {count} 条)'
    },
    previewAlt: '预览图'
  },
  settings: {
    title: '设置',
    subtitle: '配置您的换脸参数和偏好设置',
    groups: {
      parameters: '处理参数',
      preferences: '用户偏好',
      advanced: '高级设置'
    },
    labels: {
      intensity: '换脸强度',
      quality: '处理质量',
      detectionThreshold: '人脸检测阈值',
      autoDownload: '处理完成后自动下载结果',
      emailNotification: '处理完成后发送邮件通知',
      gpuAcceleration: 'GPU加速',
      saveLocation: '结果保存位置',
      faceEnhancement: '启用面部增强',
      preserveSkin: '保留原始肤色',
      timeout: '超时时间 (秒)',
      language: '语言'
    },
    values: {
      low: '低质量 (快速)',
      medium: '中等质量',
      high: '高质量 (较慢)',
      local: '本地设备',
      cloud: '云端存储'
    },
    actions: {
      reset: '恢复默认设置',
      save: '保存设置',
      resetConfirmTitle: '确认重置',
      resetConfirm: '确定要恢复默认设置吗？',
      confirm: '确定',
      saved: '设置已保存！'
    }
  },
  uploader: {
    dragDrop: '拖拽文件到此处或点击上传',
    selectFile: '选择文件',
    selectedFile: '已选择文件',
    invalidType: '不支持的文件类型',
    videoTooLong: '视频时长 ({duration}秒) 超过了15秒的最大限制。请使用视频编辑软件将长视频剪辑成15秒的片段。',
    noDuration: '无法读取视频时长信息，请确认视频文件有效'
  },
  progressbar: {
    waiting: '等待处理',
    processing: '处理中...',
    completed: '完成!'
  },
  videoplayer: {
    noSource: '暂无视频源'
  }
}
