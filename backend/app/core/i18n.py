from contextvars import ContextVar
from typing import Optional, Dict

# Context variable to store the current language
_current_lang: ContextVar[str] = ContextVar("current_lang", default="en")

TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "no_faces_source": "No faces detected in the source file, please upload a file with a face.",
        "no_faces_target": "No faces detected in the target file, please upload a file with a face.",
        "video_no_faces_warning": "Warning: No faces detected in the first frame of the target video. Processing will continue but might fail if no faces are found in subsequent frames.",
        "task_cancelled": "Task cancelled",
        "validating_files": "Validating files...",
        "initializing_engine": "Initializing face swap engine...",
        "detecting_faces": "Detecting faces...",
        "downloading_target": "Downloading target file...",
        "starting_swap": "Starting face swap task...",
        "analyzing_video": "Analyzing video and extracting frames...",
        "extracting_frames": "Extracting frames from video...",
        "merging_audio": "Merging audio...",
        "uploading_result": "Uploading result...",
        "encoding_result": "Encoding result image...",
        "processing_frames": "Processing frames: {current}/{total}",
        "reconstructing_video": "Reconstructing video...",
        "task_completed": "Task completed successfully",
        "task_failed": "Task failed: {error}",
        "download_failed": "Download failed: {error}",
        "decode_failed": "Decode failed: {error}",
        "invalid_file_type": "Invalid file type",
        "video_too_long": "Video duration exceeds the maximum allowed length of 15 seconds.",
        "face_detection_error": "Face detection error",
        "unsupported_format": "Unsupported file format"
    },
    "zh": {
        "no_faces_source": "源文件中未检测到人脸，请上传包含人脸的文件。",
        "no_faces_target": "目标文件中未检测到人脸，请上传包含人脸的文件。",
        "video_no_faces_warning": "警告：目标视频的第一帧未检测到人脸。处理将继续，但如果在后续帧中也未找到人脸，可能会失败。",
        "task_cancelled": "任务已取消",
        "validating_files": "正在验证文件...",
        "initializing_engine": "正在初始化换脸引擎...",
        "detecting_faces": "正在检测人脸...",
        "downloading_target": "正在下载目标文件...",
        "starting_swap": "正在开始换脸任务...",
        "analyzing_video": "正在分析视频并提取帧...",
        "extracting_frames": "正在从视频中提取帧...",
        "merging_audio": "正在合并音频...",
        "uploading_result": "正在上传结果...",
        "encoding_result": "正在对结果图片进行编码...",
        "processing_frames": "正在处理帧：{current}/{total}",
        "reconstructing_video": "正在重建视频...",
        "task_completed": "任务已成功完成",
        "task_failed": "任务失败：{error}",
        "download_failed": "下载失败：{error}",
        "decode_failed": "解码失败：{error}",
        "invalid_file_type": "无效的文件类型",
        "video_too_long": "视频时长超过了15秒的最大限制。",
        "face_detection_error": "人脸检测错误",
        "unsupported_format": "不支持的文件格式"
    }
}

def set_language(lang: str):
    if lang.startswith("zh"):
        _current_lang.set("zh")
    else:
        _current_lang.set("en")

def get_language() -> str:
    return _current_lang.get()

def _(key: str, **kwargs) -> str:
    lang = get_language()
    text = TRANSLATIONS.get(lang, TRANSLATIONS["en"]).get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except KeyError:
            return text
    return text
