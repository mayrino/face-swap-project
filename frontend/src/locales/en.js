export default {
  common: {
    home: 'Home',
    history: 'History',
    settings: 'Settings',
    title: 'AI Face Swap',
    processing: 'Processing...',
    cancel: 'Cancel',
    success: 'Success',
    error: 'Error',
    warning: 'Warning',
    status: 'Status: {status}',
    download: 'Download',
    preview: 'Preview'
  },
  home: {
    subtitle: 'Upload source and target images/videos to experience AI face swap',
    sourceTitle: 'Source Image',
    targetTitle: 'Target Image/Video',
    resultTitle: 'Face Swap Result',
    resultPlaceholder: 'Result will appear here',
    waitingResult: 'Waiting for result...',
    startSwap: 'Start Face Swap',
    processingModalTitle: 'Face Swapping in Progress',
    notifications: {
      selectFiles: 'Please select both source and target files',
      uploadSource: 'Uploading source file...',
      uploadTarget: 'Uploading target file...',
      submitTask: 'Submitting task...',
      taskCancelled: 'Task cancelled',
      taskFailed: 'Task failed: {error}',
      downloadStarted: 'Download started',
      previewOpened: 'Preview opened',
      noTaskToCancel: 'No task to cancel',
      cancelRequestSent: 'Cancellation request sent',
      cancelling: 'Cancelling...',
      previewNotAvailable: 'No result available for preview',
      downloadNotAvailable: 'No result available for download'
    },
    status: {
      pending: 'Pending',
      processing: 'Processing',
      completed: 'Completed',
      failed: 'Failed',
      error: 'Error',
      cancelled: 'Cancelled',
      validating: 'Validating'
    }
  },
  history: {
    title: 'History',
    subtitle: 'View your face swap history',
    filters: {
      all: 'All Status',
      pending: 'Pending',
      processing: 'Processing',
      completed: 'Completed',
      failed: 'Failed',
      cancelled: 'Cancelled',
      from: 'From:',
      to: 'To:'
    },
    loading: 'Loading...',
    noHistory: 'No history records found',
    taskID: 'Task #',
    createdAt: 'Created at:',
    updatedAt: 'Updated at:',
    errorMessage: 'Error: {error}',
    actions: {
      execute: 'Execute',
      executing: 'Executing...',
      viewResult: 'View Result',
      download: 'Download',
      retry: 'Retry',
      retrying: 'Retrying...'
    },
    pagination: {
      first: 'First',
      last: 'Last',
      prev: 'Prev',
      next: 'Next',
      info: 'Page {current} of {total} ({count} items)'
    },
    previewAlt: 'Preview'
  },
  settings: {
    title: 'Settings',
    subtitle: 'Configure your face swap parameters and preferences',
    groups: {
      parameters: 'Processing Parameters',
      preferences: 'User Preferences',
      advanced: 'Advanced Settings'
    },
    labels: {
      intensity: 'Swap Intensity',
      quality: 'Quality',
      detectionThreshold: 'Detection Threshold',
      autoDownload: 'Auto-download result when completed',
      emailNotification: 'Send email notification when completed',
      gpuAcceleration: 'GPU Acceleration',
      saveLocation: 'Save Location',
      faceEnhancement: 'Enable Face Enhancement',
      preserveSkin: 'Preserve Original Skin Tone',
      timeout: 'Timeout (seconds)',
      language: 'Language'
    },
    values: {
      low: 'Low (Fast)',
      medium: 'Medium',
      high: 'High (Slow)',
      local: 'Local Device',
      cloud: 'Cloud Storage'
    },
    actions: {
      reset: 'Reset to Defaults',
      save: 'Save Settings',
      resetConfirmTitle: 'Confirm Reset',
      resetConfirm: 'Are you sure you want to reset to defaults?',
      confirm: 'Confirm',
      saved: 'Settings saved!'
    }
  },
  uploader: {
    dragDrop: 'Drag & drop file here or click to upload',
    selectFile: 'Select File',
    selectedFile: 'Selected File',
    invalidType: 'Unsupported file type',
    videoTooLong: 'Video duration ({duration}s) exceeds the maximum limit of 15 seconds. Please trim it.',
    noDuration: 'Could not get video duration, please confirm the video file is valid.'
  },
  progressbar: {
    waiting: 'Waiting for processing',
    processing: 'Processing...',
    completed: 'Completed!'
  },
  videoplayer: {
    noSource: 'No video source available'
  }
}
