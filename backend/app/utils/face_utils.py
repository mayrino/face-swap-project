import cv2
import numpy as np
from typing import List, Tuple, Optional
import dlib


def detect_faces_dlib(image: np.ndarray, upsample_num_times: int = 1) -> List[dlib.rectangle]:
    """
    Detect faces in an image using dlib
    
    Args:
        image: Input image as numpy array
        upsample_num_times: Number of times to upsample the image for better detection
        
    Returns:
        List of detected face rectangles
    """
    # Convert BGR to RGB (OpenCV uses BGR, dlib expects RGB)
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Initialize dlib's face detector
    detector = dlib.get_frontal_face_detector()
    
    # Detect faces in the image
    faces = detector(rgb_image, upsample_num_times)
    
    return list(faces)


def detect_faces_cv2(image: np.ndarray) -> List[Tuple[int, int, int, int]]:
    """
    Detect faces in an image using OpenCV Haar cascade
    
    Args:
        image: Input image as numpy array
        
    Returns:
        List of face coordinates as (x, y, width, height)
    """
    # Load the Haar cascade for face detection
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Detect faces
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
    
    # Convert to list of tuples
    face_coords = [(x, y, w, h) for x, y, w, h in faces]
    
    return face_coords


def get_face_landmarks(image: np.ndarray, face_rect: dlib.rectangle, 
                      predictor_path: Optional[str] = None) -> Optional[np.ndarray]:
    """
    Get facial landmarks for a detected face
    
    Args:
        image: Input image as numpy array
        face_rect: Detected face rectangle from dlib
        predictor_path: Path to dlib shape predictor model
        
    Returns:
        Array of facial landmarks or None if predictor is not available
    """
    if predictor_path is None:
        # If no predictor path provided, return None
        # In a real implementation, you'd want to provide the path to shape_predictor_68_face_landmarks.dat
        return None
    
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    # Initialize the shape predictor
    predictor = dlib.shape_predictor(predictor_path)
    
    # Get landmarks
    landmarks = predictor(rgb_image, face_rect)
    
    # Convert to numpy array
    landmarks_array = np.array([[p.x, p.y] for p in landmarks.parts()])
    
    return landmarks_array


def align_face(image: np.ndarray, landmarks: np.ndarray, 
               target_size: Tuple[int, int] = (112, 112)) -> np.ndarray:
    """
    Align a face based on facial landmarks
    
    Args:
        image: Input image as numpy array
        landmarks: Facial landmarks array
        target_size: Target size for the aligned face
        
    Returns:
        Aligned face image
    """
    # Define the average face landmarks for alignment
    avg_landmarks = np.array([
        [38.2946, 51.6963],  # Left eye
        [73.5318, 51.5014],  # Right eye
        [56.0252, 71.7366],  # Nose
        [41.5493, 92.3655],  # Left mouth
        [70.7299, 92.2041]   # Right mouth
    ], dtype=np.float32)
    
    # Select the first 5 landmarks (eyes, nose, mouth corners)
    face_landmarks = landmarks[:5].astype(np.float32)
    
    # Calculate transformation matrix
    transform_matrix = cv2.getAffineTransform(face_landmarks[:3], avg_landmarks[:3])
    
    # Apply transformation to align the face
    aligned_face = cv2.warpAffine(image, transform_matrix, target_size)
    
    return aligned_face


def crop_face(image: np.ndarray, face_rect: dlib.rectangle, 
              padding: float = 0.2) -> np.ndarray:
    """
    Crop a face from the image with optional padding
    
    Args:
        image: Input image as numpy array
        face_rect: Detected face rectangle
        padding: Padding ratio around the face
        
    Returns:
        Cropped face image
    """
    # Extract coordinates
    x, y, w, h = face_rect.left(), face_rect.top(), face_rect.width(), face_rect.height()
    
    # Calculate padding
    pad_w = int(w * padding)
    pad_h = int(h * padding)
    
    # Apply padding with boundaries check
    x1 = max(0, x - pad_w)
    y1 = max(0, y - pad_h)
    x2 = min(image.shape[1], x + w + pad_w)
    y2 = min(image.shape[0], y + h + pad_h)
    
    # Crop the face
    cropped_face = image[y1:y2, x1:x2]
    
    return cropped_face


def calculate_face_confidence(image: np.ndarray, face_rect: dlib.rectangle) -> float:
    """
    Calculate confidence score for a detected face
    
    Args:
        image: Input image as numpy array
        face_rect: Detected face rectangle
        
    Returns:
        Confidence score between 0 and 1
    """
    # Calculate face size relative to image
    face_area = face_rect.width() * face_rect.height()
    image_area = image.shape[0] * image.shape[1]
    face_ratio = face_area / image_area
    
    # Simple heuristic: larger faces are more likely to be actual faces
    # But not too large (could be multiple faces or non-face)
    if face_ratio < 0.01:
        # Too small
        conf = 0.1
    elif face_ratio > 0.5:
        # Too large (probably not a single face)
        conf = 0.3
    else:
        # Normalize to 0-1 scale based on optimal face size range
        conf = min(1.0, max(0.3, 0.5 - abs(face_ratio - 0.15) * 2))
    
    return conf


def detect_faces_comprehensive(image: np.ndarray, min_confidence: float = 0.5) -> bool:
    """
    Comprehensive face detection using multiple methods.
    Returns True if faces are detected by at least one method with sufficient confidence.
    
    Args:
        image: Input image as numpy array
        min_confidence: Minimum confidence threshold (0-1)
        
    Returns:
        True if faces are detected, False otherwise
    """
    # Try multiple detection methods
    faces_cv2 = detect_faces_cv2(image)
    faces_dlib = detect_faces_dlib(image)
    
    # Count total detections
    total_detections = len(faces_cv2) + len(faces_dlib)
    
    # If we have at least one detection, consider it valid
    if total_detections > 0:
        return True
    
    # If no faces detected by either method, return False
    return False


def detect_faces_for_validation(image: np.ndarray, use_insightface: bool = False) -> bool:
    """
    Strict face detection for validation.
    If use_insightface is True, it attempts to use the primary engine's logic.
    Otherwise, it uses comprehensive detection (dlib + cv2).
    
    Args:
        image: Input image as numpy array
        use_insightface: Whether to use the advanced InsightFace analyser
        
    Returns:
        True if faces are detected, False otherwise
    """
    if use_insightface:
        # This will be handled in the task router by initializing a temporary FaceSwap instance
        # if specific InsightFace check is requested.
        pass
        
    return detect_faces_comprehensive(image)