import asyncio
import os
from typing import Optional
from pathlib import Path


async def process_video_task(source_path: str, target_path: str, output_path: str) -> str:
    """
    Process a video face swap task
    
    Args:
        source_path: Path to source image containing face to swap
        target_path: Path to target video containing faces to replace
        output_path: Path to save the result video
        
    Returns:
        Path to the output video
    """
    import cv2
    from ..utils.video_utils import extract_frames, create_video_from_frames
    from ..face_swap import FaceSwap
    import tempfile
    import os
    
    print(f"Processing video task: {source_path} -> {target_path}")
    
    # Load source face image
    source_img = cv2.imread(source_path)
    if source_img is None:
        raise ValueError(f"Could not load source image from {source_path}")
    
    # Create temporary directory for frames
    with tempfile.TemporaryDirectory() as temp_dir:
        # Extract frames from target video
        frame_paths = extract_frames(target_path, temp_dir)
        
        # Initialize face swapper with model path
        model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'models', 'inswapper_128.onnx')
        if not os.path.exists(model_path):
            print(f"Model not found at {model_path}, using basic face swap")
            model_path = None
        face_swapper = FaceSwap(model_path=model_path)
        
        # Process each frame
        for i, frame_path in enumerate(frame_paths):
            print(f"Processing frame {i+1}/{len(frame_paths)}")
            
            # Load frame
            frame = cv2.imread(frame_path)
            if frame is None:
                continue
            
            # Perform face swap on frame
            try:
                swapped_frame = face_swapper.swap_faces(source_img, frame)
                # Save swapped frame
                cv2.imwrite(frame_path, swapped_frame)
            except ValueError as e:
                # If no face is detected in target frame, keep original
                print(f"No face detected in frame {i+1}, keeping original")
                continue
        
        # Create output video from processed frames
        fps = 30  # Default FPS, can be extracted from original video
        result_path = create_video_from_frames(os.path.dirname(frame_paths[0]), output_path, fps)
    
    return result_path


def extract_frames(video_path: str, output_dir: str) -> list:
    """
    Extract frames from video
    
    Args:
        video_path: Path to input video
        output_dir: Directory to save extracted frames
        
    Returns:
        List of paths to extracted frames
    """
    from ..utils.video_utils import extract_frames as extract_utility_frames
    # Use the utility function to extract frames
    return extract_utility_frames(video_path, output_dir)


def reconstruct_video(frames_dir: str, fps: int, output_path: str) -> str:
    """
    Reconstruct video from frames
    
    Args:
        frames_dir: Directory containing frames
        fps: Frames per second for output video
        output_path: Path to save reconstructed video
        
    Returns:
        Path to the output video
    """
    from ..utils.video_utils import create_video_from_frames, create_video_from_frames_ffmpeg
    # Use the ffmpeg-based function for better codec support, fallback to OpenCV
    try:
        # Use the ffmpeg-based utility function to create video from frames
        return create_video_from_frames_ffmpeg(frames_dir, output_path, float(fps))
    except Exception as e:
        print(f"FFmpeg video creation failed: {e}, falling back to OpenCV method")
        # Fall back to the OpenCV-based function
        return create_video_from_frames(frames_dir, output_path, float(fps))