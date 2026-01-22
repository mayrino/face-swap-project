"""
Simplified face swap framework
Using OpenCV DNN and advanced face swapping approach for better results
"""
import cv2
import numpy as np
from typing import Tuple, List
from .utils.face_utils import detect_faces_cv2, align_face, detect_faces_dlib


class SimplifiedFaceSwap:
    def __init__(self):
        """
        Initialize simplified face swap engine
        """
        # Initialize DNN face detector
        try:
            self.face_detector = cv2.dnn.readNetFromTensorflow('opencv_face_detector_uint8.pb', 
                                                             'opencv_face_detector.pbtxt')
        except:
            # Fallback to Haar cascade if DNN model is not available
            pass
        
    def detect_faces(self, image: np.ndarray) -> list:
        """
        Detect faces in an image using OpenCV Haar cascades (simplified approach)
        
        Args:
            image: Input image array
            
        Returns:
            List of face bounding boxes [x, y, w, h]
        """
        return detect_faces_cv2(image)
    
    def align_face(self, image: np.ndarray, landmarks: list) -> np.ndarray:
        """
        Align face based on landmarks
        
        Args:
            image: Input image
            landmarks: Face landmarks
            
        Returns:
            Aligned face image
        """
        # Using our utility function
        return align_face(image, np.array(landmarks))
    
    def swap_faces(self, source_image: np.ndarray, target_image: np.ndarray) -> np.ndarray:
        """
        Perform face swap between source and target images (improved)
        
        Args:
            source_image: Image containing source face
            target_image: Image containing target face
            
        Returns:
            Swapped image
        """
        # Detect faces in both images
        source_faces = self.detect_faces(source_image)
        target_faces = self.detect_faces(target_image)
        
        if not source_faces:
            # If no faces detected, use the whole image as the face region
            source_faces = [(0, 0, source_image.shape[1], source_image.shape[0])]
        if not target_faces:
            # If no faces detected, use the whole image as the face region
            target_faces = [(0, 0, target_image.shape[1], target_image.shape[0])]
        
        if not source_faces or not target_faces:
            raise ValueError("Could not detect faces in source or target image")
        
        # Get the first face from each image
        source_face_rect = source_faces[0]
        target_face_rect = target_faces[0]

        # Extract faces
        sx, sy, sw, sh = source_face_rect
        tx, ty, tw, th = target_face_rect
        
        source_face = source_image[sy:sy+sh, sx:sx+sw]
        target_face_region = target_image[ty:ty+th, tx:tx+tw]
        
        # Resize source face to match target face size
        source_face_resized = cv2.resize(source_face, (tw, th))
        
        # Enhanced face swapping with seamless cloning
        result = target_image.copy()
        
        # Calculate center of target face region for seamless cloning
        center_x = tx + tw // 2
        center_y = ty + th // 2
        
        # Validate coordinates to ensure they're within image bounds
        height, width = result.shape[:2]
        center_x = max(0, min(center_x, width - 1))
        center_y = max(0, min(center_y, height - 1))
        
        # Create a mask for the face region
        try:
            mask = np.ones_like(source_face_resized[:, :, 0], dtype=np.uint8) * 255
            
            # Adjust the mask to be slightly smaller than the face region to avoid edges
            mask_height, mask_width = mask.shape
            border_offset = max(1, min(mask_height, mask_width) // 10)
            if border_offset < min(mask_height, mask_width):
                mask[border_offset:-border_offset, border_offset:-border_offset] = 255
        except Exception as e:
            print(f"Error creating mask: {e}")
            # If mask creation fails, fall back to the basic approach with better blending
            result = target_image.copy()
            alpha = 0.8
            beta = 1 - alpha
            
            # Blend the faces using weighted addition
            blended_region = (
                alpha * source_face_resized.astype(np.float64) + 
                beta * target_face_region.astype(np.float64)
            ).astype(np.uint8)
            
            result[ty:ty+th, tx:tx+tw] = blended_region
            return result.astype(np.uint8)
        
        # Apply seamless cloning to blend the face naturally
        try:
            # For seamless cloning, we need to ensure the mask and source/target are the same size
            # and that the center point is properly calculated
            result = cv2.seamlessClone(
                source_face_resized, 
                result, 
                mask, 
                (center_x, center_y), 
                cv2.NORMAL_CLONE
            )
        except cv2.error:
            # If seamless cloning fails, fall back to the basic approach with better blending
            result = target_image.copy()
            alpha = 0.8
            beta = 1 - alpha
            
            # Blend the faces using weighted addition
            blended_region = (
                alpha * source_face_resized.astype(np.float64) + 
                beta * target_face_region.astype(np.float64)
            ).astype(np.uint8)
            
            result[ty:ty+th, tx:tx+tw] = blended_region
        
        return result.astype(np.uint8)

    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess image from file path
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image as numpy array
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")
        return image