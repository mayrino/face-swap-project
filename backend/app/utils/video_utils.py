import cv2
import numpy as np
from typing import Tuple, List, Optional
import os


def extract_first_frame(video_path: str, output_path: str = None) -> Optional[bytes]:
    """
    Extract the first frame from a video file.
    
    Args:
        video_path: Path to the video file
        output_path: Optional path to save the frame as an image file
        
    Returns:
        The first frame as JPEG bytes, or None if extraction fails
    """
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print(f"Cannot open video file: {video_path}")
        return None
    
    ret, frame = cap.read()
    cap.release()
    
    if not ret or frame is None:
        print(f"Cannot read first frame from: {video_path}")
        return None
    
    # Encode frame as JPEG
    _, encoded = cv2.imencode('.jpg', frame)
    if encoded is None:
        return None
    
    frame_bytes = encoded.tobytes()
    
    # Optionally save to file
    if output_path:
        with open(output_path, 'wb') as f:
            f.write(frame_bytes)
    
    return frame_bytes


def extract_first_frame_from_bytes(video_data: bytes, video_ext: str = 'mp4') -> Optional[bytes]:
    """
    Extract the first frame from video data (bytes).
    
    Args:
        video_data: Video file content as bytes
        video_ext: Video file extension
        
    Returns:
        The first frame as JPEG bytes, or None if extraction fails
    """
    import tempfile
    
    # Write video data to temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{video_ext}') as temp_file:
        temp_file.write(video_data)
        temp_path = temp_file.name
    
    try:
        frame_bytes = extract_first_frame(temp_path)
        return frame_bytes
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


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


def extract_frames(video_path: str, output_dir: str, frame_interval: int = 1, cancellation_callback: callable = None) -> List[str]:
    """
    Extract frames from video at specified intervals.
    Supports cancellation via callback.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    try:
        # Get original FPS to calculate proper timing
        original_fps = cap.get(cv2.CAP_PROP_FPS)
        if original_fps <= 0:
            original_fps = 30.0  # Default FPS if cannot read
        
        frame_number = 0
        saved_frame_paths = []
        
        while True:
            # Check for cancellation
            if cancellation_callback:
                cancellation_callback()
                
            ret, frame = cap.read()
            if not ret:
                break
            
            if frame_number % frame_interval == 0:
                frame_path = os.path.join(output_dir, f"frame_{frame_number:06d}.jpg")
                cv2.imwrite(frame_path, frame)
                saved_frame_paths.append(frame_path)
            
            frame_number += 1
        
        return saved_frame_paths
    finally:
        cap.release()


def create_video_from_frames(frames_dir: str, output_path: str, fps: float = 30.0, cancellation_callback: callable = None) -> str:
    """
    Create a video from a sequence of frames.
    Supports cancellation via callback.
    """
    # Get all frame files and sort them properly by numeric part of filename
    frame_files = [f for f in os.listdir(frames_dir) if f.endswith(('.jpg', '.jpeg', '.png'))]
    
    # Sort frames numerically based on the frame number in the filename (e.g., frame_000001.jpg)
    import re
    def natural_sort_key(filename):
        # Extract the numeric part from the filename (e.g., from "frame_000001.jpg" extract 1)
        match = re.search(r'\d+', filename)
        return int(match.group()) if match else 0
    
    frame_files.sort(key=natural_sort_key)
    
    if not frame_files:
        raise ValueError(f"No frames found in directory: {frames_dir}")
    
    # Read the first frame to get dimensions
    first_frame_path = os.path.join(frames_dir, frame_files[0])
    first_frame = cv2.imread(first_frame_path)
    if first_frame is None:
        raise ValueError(f"Could not read first frame: {first_frame_path}")
    height, width, layers = first_frame.shape
    
    # Try different codecs in order of preference for better compatibility
    codecs_to_try = [
        ('H264', 'mp4'),  # H.264 codec
        ('X264', 'mp4'),  # Alternative H.264
        ('mp4v', 'mp4'),  # MPEG-4 Part 2
        ('MJPG', 'avi'),  # Motion JPEG
        ('XVID', 'avi'),  # Xvid
    ]
    
    video_writer = None
    selected_codec = None
    
    for codec, ext in codecs_to_try:
        # Adjust output path based on extension
        if not output_path.lower().endswith(ext):
            adjusted_output_path = output_path.rsplit('.', 1)[0] + '.' + ext
        else:
            adjusted_output_path = output_path
            
        fourcc = cv2.VideoWriter_fourcc(*codec)
        video_writer = cv2.VideoWriter(adjusted_output_path, fourcc, fps, (width, height))

        if video_writer.isOpened():
            output_path = adjusted_output_path
            selected_codec = codec
            print(f"Successfully initialized video writer with {codec} codec")
            break
        else:
            if video_writer:
                video_writer.release()
            video_writer = None
    
    if video_writer is None or not video_writer.isOpened():
        # Last resort: try default codec
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        if not video_writer.isOpened():
            raise ValueError(f"Could not initialize video writer for {output_path} with any codec")
        else:
            print(f"Initialized video writer with fallback mp4v codec")
    
    # Write frames to video
    for frame_file in frame_files:
        # Check for cancellation
        if cancellation_callback:
            cancellation_callback()
            
        frame_path = os.path.join(frames_dir, frame_file)
        frame = cv2.imread(frame_path)
        if frame is not None:
            # Ensure the frame has the correct dimensions
            if frame.shape[0] != height or frame.shape[1] != width:
                frame = cv2.resize(frame, (width, height))
            video_writer.write(frame)
        else:
            print(f"Warning: Could not read frame {frame_path}, skipping")
    
    # Release everything
    video_writer.release()
    
    # Verify that the video file was created successfully
    if not os.path.exists(output_path) or os.path.getsize(output_path) == 0:
        raise ValueError(f"Failed to create video file: {output_path}")
    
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


def extract_frames_with_limit(video_path: str, output_dir: str, max_frames: int = None, frame_interval: int = 1) -> List[str]:
    """
    Extract frames from video with a maximum frame limit
    
    Args:
        video_path: Path to the input video
        output_dir: Directory to save extracted frames
        max_frames: Maximum number of frames to extract (None for no limit)
        frame_interval: Interval between frames to extract
        
    Returns:
        List of paths to extracted frames
    """
    os.makedirs(output_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video file: {video_path}")
    
    frame_number = 0
    saved_frame_paths = []
    extracted_count = 0
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        if frame_number % frame_interval == 0:
            if max_frames is not None and extracted_count >= max_frames:
                break
                
            frame_path = os.path.join(output_dir, f"frame_{frame_number:06d}.jpg")
            cv2.imwrite(frame_path, frame)
            saved_frame_paths.append(frame_path)
            extracted_count += 1
        
        frame_number += 1
    
    cap.release()
    
    return saved_frame_paths


def extract_audio(input_video_path: str, output_audio_path: str) -> str:
    """
    Extract audio from a video file using ffmpeg
    
    Args:
        input_video_path: Path to input video with audio
        output_audio_path: Path to save extracted audio
        
    Returns:
        Path to the extracted audio file
    """
    try:
        import subprocess
        import os
        
        # Command to extract audio using ffmpeg
        cmd = [
            'ffmpeg',
            '-i', input_video_path,
            '-vn',                  # No video
            '-acodec', 'aac',      # Audio codec AAC
            '-y',                 # Overwrite output file if exists
            output_audio_path
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        
        if os.path.exists(output_audio_path) and os.path.getsize(output_audio_path) > 0:
            return output_audio_path
        else:
            print(f"Warning: Could not extract audio, file not created: {output_audio_path}")
            return None
            
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error during audio extraction: {e.stderr.decode()}")
        return None
    except FileNotFoundError:
        print("FFmpeg not found, cannot extract audio")
        return None


def merge_audio_with_video(video_path: str, audio_path: str, output_path: str) -> str:
    """
    Merge audio from one file with video from another file using ffmpeg
    
    Args:
        video_path: Path to video file (without audio)
        audio_path: Path to audio source (could be original video)
        output_path: Path to save the merged video with audio
        
    Returns:
        Path to the merged video file
    """
    try:
        import subprocess
        import os
        
        # Command to merge video and audio using ffmpeg
        cmd = [
            'ffmpeg',
            '-i', video_path,      # Input video (processed)
            '-i', audio_path,     # Input audio (from original)
            '-c:v', 'copy',       # Copy video stream
            '-c:a', 'aac',        # Encode audio as AAC
            '-strict', 'experimental',
            '-y',                 # Overwrite output file if exists
            output_path
        ]
        
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return output_path
        else:
            raise ValueError(f"Failed to create merged video with audio: {output_path}")
            
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error: {e.stderr.decode()}")
        # If ffmpeg fails, return the video without audio
        if os.path.exists(video_path):
            return video_path
        else:
            raise ValueError(f"FFmpeg failed and no video file available: {e}")
    except FileNotFoundError:
        print("FFmpeg not found, returning video without audio")
        # If ffmpeg is not available, return the video without audio
        if os.path.exists(video_path):
            return video_path
        else:
            raise ValueError("FFmpeg not found and no video file available")


def create_video_from_frames_ffmpeg(frames_dir: str, output_path: str, fps: float = 30.0) -> str:
    """
    Create a video from a sequence of frames using ffmpeg for better codec support
    
    Args:
        frames_dir: Directory containing frames (named in sequence)
        output_path: Path to save the output video
        fps: Frames per second for the output video
        
    Returns:
        Path to the created video
    """
    try:
        import subprocess
        import os
        import glob
        
        # Get all frame files and sort them
        frame_files = glob.glob(os.path.join(frames_dir, "*.jpg")) + \
                     glob.glob(os.path.join(frames_dir, "*.jpeg")) + \
                     glob.glob(os.path.join(frames_dir, "*.png"))
        
        if not frame_files:
            raise ValueError(f"No frames found in directory: {frames_dir}")
        
        # Sort frames numerically based on the frame number in the filename (e.g., frame_000001.jpg)
        import re
        def natural_sort_key(filename):
            match = re.search(r'\d+', os.path.basename(filename))
            return int(match.group()) if match else 0
        
        frame_files.sort(key=natural_sort_key)
        
        # Use the image2 format to create video from image sequence directly
        # This preserves the original timing based on the FPS provided
        cmd = [
            'ffmpeg',
            '-r', str(fps),  # Input framerate (controls how fast we read images)
            '-f', 'image2',  # Input format
            '-pattern_type', 'glob',  # Use glob pattern matching
            '-i', os.path.join(frames_dir, "*.jpg"),  # Input images
            '-vcodec', 'libx264',  # Video codec
            '-pix_fmt', 'yuv420p',  # Pixel format for compatibility
            '-r', str(fps),  # Output framerate (controls playback speed)
            '-y',  # Overwrite output
            output_path
        ]
        
        # Execute the command
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        
        # Verify that the video file was created successfully
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return output_path
        else:
            raise ValueError(f"Failed to create video file: {output_path}")
            
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg error during video creation: {e.stderr.decode()}")
        # If ffmpeg fails, raise an exception
        raise ValueError(f"FFmpeg failed to create video: {e}")
    except FileNotFoundError:
        print("FFmpeg not found, falling back to OpenCV")
        # If ffmpeg is not available, fall back to OpenCV method
        return create_video_from_frames(frames_dir, output_path, fps)