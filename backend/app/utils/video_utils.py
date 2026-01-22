import cv2
import numpy as np
from typing import Tuple, List
import os


def get_video_info(video_path: str) -> dict:
    """
    Get video information (duration, fps, resolution, etc.)
    
    Args:
        video_path: Path to the video file
        
    Returns:
        Dictionary containing video information
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = frame_count / fps if fps > 0 else 0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    cap.release()
    
    return {
        'fps': fps,
        'frame_count': frame_count,
        'duration': duration,
        'width': width,
        'height': height
    }


def extract_frames(video_path: str, output_dir: str, frame_interval: int = 1) -> List[str]:
    """
    Extract frames from video at specified intervals
    
    Args:
        video_path: Path to the input video
        output_dir: Directory to save extracted frames
        frame_interval: Interval between frames to extract (1 = every frame, 2 = every 2nd frame, etc.)
        
    Returns:
        List of paths to extracted frames
    """
    os.makedirs(output_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    frame_number = 0
    saved_frame_paths = []
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        if frame_number % frame_interval == 0:
            frame_path = os.path.join(output_dir, f"frame_{frame_number:06d}.jpg")
            cv2.imwrite(frame_path, frame)
            saved_frame_paths.append(frame_path)
        
        frame_number += 1
    
    cap.release()
    
    return saved_frame_paths


def create_video_from_frames(frames_dir: str, output_path: str, fps: float = 30.0) -> str:
    """
    Create a video from a sequence of frames
    
    Args:
        frames_dir: Directory containing frames (named in sequence)
        output_path: Path to save the output video
        fps: Frames per second for the output video
        
    Returns:
        Path to the created video
    """
    # Get all frame files and sort them
    frame_files = [f for f in os.listdir(frames_dir) if f.endswith(('.jpg', '.jpeg', '.png'))]
    frame_files.sort()
    
    if not frame_files:
        raise ValueError(f"No frames found in directory: {frames_dir}")
    
    # Read the first frame to get dimensions
    first_frame_path = os.path.join(frames_dir, frame_files[0])
    first_frame = cv2.imread(first_frame_path)
    height, width, layers = first_frame.shape
    
    # Define codec and create VideoWriter
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    video_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    # Write frames to video
    for frame_file in frame_files:
        frame_path = os.path.join(frames_dir, frame_file)
        frame = cv2.imread(frame_path)
        video_writer.write(frame)
    
    # Release everything
    video_writer.release()
    
    return output_path


def resize_video(video_path: str, output_path: str, width: int, height: int) -> str:
    """
    Resize a video to specified dimensions
    
    Args:
        video_path: Path to the input video
        output_path: Path to save the resized video
        width: Target width
        height: Target height
        
    Returns:
        Path to the resized video
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    fps = cap.get(cv2.CAP_PROP_FPS)
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    video_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        resized_frame = cv2.resize(frame, (width, height))
        video_writer.write(resized_frame)
    
    cap.release()
    video_writer.release()
    
    return output_path