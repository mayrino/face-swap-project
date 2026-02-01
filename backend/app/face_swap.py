"""
Face swap framework
Advanced implementation focused on image face swapping with improved algorithms
"""
import cv2
import numpy as np
import os
from typing import Tuple, List, Optional

# Set insightface models directory early to avoid downloading to home directory
models_dir_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
os.environ['INSIGHTFACE_ROOT'] = os.path.dirname(models_dir_path)  # Points to /backend/ directory

from .face_swap_simplified import SimplifiedFaceSwap
from .utils.face_utils import detect_faces_dlib, get_face_landmarks


class FaceSwap:
    def __init__(self, model_path: Optional[str] = None, use_gpu: bool = True, detection_threshold: float = 0.5):
        """
        Initialize face swap engine with advanced approach
        Will be extended for video support later
        
        Args:
            model_path: Optional path to face recognition model for better face matching
            use_gpu: Whether to use GPU acceleration if available
            detection_threshold: Face detection confidence threshold (0.1-0.9)
        """
        self.simpler_swapper = SimplifiedFaceSwap()
        self.model_path = model_path
        self.use_gpu = use_gpu
        self.detection_threshold = detection_threshold
        
        # Initialize face analysis components
        self.analyser = None
        self.swapper = None
        
        if model_path:
            try:
                import insightface
                import onnxruntime as rt
                import os
                
                # Models directory already set at module level
                models_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'models')
                
                # Initialize the swapper model directly from the provided path
                # Choose providers based on GPU setting
                if use_gpu:
                    providers = ['CPUExecutionProvider']
                    if hasattr(rt, 'get_available_providers'):
                        available_providers = rt.get_available_providers()
                        if 'CUDAExecutionProvider' in available_providers:
                            providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
                            print("GPU acceleration enabled: Using CUDA")
                else:
                    providers = ['CPUExecutionProvider']
                    print("GPU acceleration disabled: Using CPU only")
                
                self.swapper = insightface.model_zoo.get_model(model_path, providers=providers)
                
                # Initialize analyser separately, but check for local model first
                buffalo_path = os.path.join(models_dir, "buffalo_l")
                
                if os.path.exists(buffalo_path):
                    # Local buffalo_l model exists, use it
                    try:
                        # Initialize FaceAnalysis with the local models directory as root
                        # This prevents downloading to home directory
                        self.analyser = insightface.app.FaceAnalysis(name="buffalo_l", root=os.path.dirname(models_dir))
                        self.analyser.prepare(ctx_id=0, det_size=(640, 640))
                        print("Successfully loaded local buffalo_l model")
                    except Exception as e:
                        print(f"Warning: Could not load face analyser from local directory: {e}")
                        # Don't initialize analyser to avoid automatic download
                        self.analyser = None
                else:
                    print(f"Local buffalo_l model not found at {buffalo_path}, will attempt to download to local directory")
                    try:
                        # Initialize FaceAnalysis with the local models directory as root
                        # This will cause InsightFace to download the model to the local directory
                        self.analyser = insightface.app.FaceAnalysis(name="buffalo_l", root=os.path.dirname(models_dir))
                        self.analyser.prepare(ctx_id=0, det_size=(640, 640))
                        print("Successfully loaded buffalo_l model (downloaded to local directory if needed)")
                    except Exception as e:
                        print(f"Warning: Could not load/download face analyser: {e}")
                        self.analyser = None
                
                print(f"Successfully loaded face swapper model from {model_path}")
            except ImportError:
                print("Warning: insightface or onnxruntime not installed, using basic face swap")
                self.model_path = None
            except Exception as e:
                print(f"Warning: Could not load face recognition model from {model_path}: {e}")
                self.model_path = None
        else:
            print("No model path provided, using basic face swap")
        
    def detect_faces(self, image: np.ndarray) -> list:
        """
        Detect faces in an image
        
        Args:
            image: Input image array
            
        Returns:
            List of face bounding boxes [x, y, w, h]
        """
        return self.simpler_swapper.detect_faces(image)
    
    def align_face(self, image: np.ndarray, landmarks: list) -> np.ndarray:
        """
        Align face based on landmarks
        
        Args:
            image: Input image
            landmarks: Face landmarks
            
        Returns:
            Aligned face image
        """
        return self.simpler_swapper.align_face(image, landmarks)
    
    def swap_faces(self, source_image: np.ndarray, target_image: np.ndarray) -> np.ndarray:
        """
        Perform face swap between source and target images
        
        Args:
            source_image: Image containing source face
            target_image: Image containing target face
            
        Returns:
            Swapped image
        """
        # If we have a loaded swapper model, use it for better results
        if self.swapper is not None:
            # If we also have an analyser (face detection model), use both
            if self.analyser is not None:
                try:
                    # Detect faces using insightface analyser
                    source_faces = self.analyser.get(source_image)
                    target_faces = self.analyser.get(target_image)
                    
                    if len(source_faces) > 0 and len(target_faces) > 0:
                        # Take the face with the highest confidence (first one)
                        source_face = source_faces[0]
                        target_face = target_faces[0]
                        
                        # Perform the face swap using the loaded model
                        result = self.swapper.get(
                            target_image, target_face, source_face, paste_back=True
                        )
                        return result
                    else:
                        print("No faces detected by insightface, falling back to basic method")
                except Exception as e:
                    print(f"Error using loaded swapper model: {e}, falling back to basic method")
            else:
                print("Face analyser not available, using swapper with simplified face detection")
                # Try to use the swapper with simplified face detection
                # For now, fall back to basic method when analyser is not available
        else:
            # If no swapper is available, use the basic method
            pass
        
        # Use the advanced swap method for better results
        return self.advanced_swap_faces(source_image, target_image)
    
    def advanced_swap_faces(self, source_image: np.ndarray, target_image: np.ndarray, 
                           source_face_index: int = 0, target_face_index: int = 0) -> np.ndarray:
        """
        Advanced face swap with multiple face selection and better blending
        
        Args:
            source_image: Image containing source face(s)
            target_image: Image containing target face(s)
            source_face_index: Index of source face to use (default: 0)
            target_face_index: Index of target face to replace (default: 0)
            
        Returns:
            Swapped image with improved blending
        """
        # Detect faces in both images
        source_faces = self.simpler_swapper.detect_faces(source_image)
        target_faces = self.simpler_swapper.detect_faces(target_image)
        
        if not source_faces:
            # If no faces detected, use the whole image as the face region
            source_faces = [(0, 0, source_image.shape[1], source_image.shape[0])]
        if not target_faces:
            # If no faces detected, use the whole image as the face region
            target_faces = [(0, 0, target_image.shape[1], target_image.shape[0])]
        
        if not source_faces or not target_faces:
            raise ValueError("Could not detect faces in source or target image")
        
        if len(source_faces) <= source_face_index or len(target_faces) <= target_face_index:
            raise ValueError("Face index out of range")
        
        # Get the selected faces
        source_face_rect = source_faces[source_face_index]
        target_face_rect = target_faces[target_face_index]
        
        # Extract faces
        sx, sy, sw, sh = source_face_rect
        tx, ty, tw, th = target_face_rect
        
        source_face = source_image[sy:sy+sh, sx:sx+sw]
        target_face_region = target_image[ty:ty+th, tx:tx+tw]
        
        # Resize source face to match target face size
        source_face_resized = cv2.resize(source_face, (tw, th))
        
        # Enhanced face swapping with better blending
        result = target_image.copy()
        
        # Calculate center of target face region for seamless cloning
        center_x = tx + tw // 2
        center_y = ty + th // 2
        
        # Validate coordinates to ensure they're within image bounds
        height, width = result.shape[:2]
        center_x = max(0, min(center_x, width - 1))
        center_y = max(0, min(center_y, height - 1))
        
        # Create a refined mask for better blending
        try:
            mask = self._create_blending_mask(source_face_resized.shape[:2])
        except Exception as e:
            print(f"Error creating blending mask: {e}")
            # Fallback to manual blending
            return self._manual_blend(result, source_face_resized, tx, ty, tw, th)
        
        # Apply seamless cloning for natural blending
        try:
            result = cv2.seamlessClone(
                source_face_resized, 
                result, 
                mask, 
                (center_x, center_y), 
                cv2.MIXED_CLONE  # MIXED_CLONE often gives better results
            )
        except cv2.error as e:
            print(f"Seamless clone error: {e}")
            # Fallback to manual blending if seamless cloning fails
            result = self._manual_blend(result, source_face_resized, tx, ty, tw, th)
        
        return result.astype(np.uint8)
    
    def _create_blending_mask(self, shape: Tuple[int, int]) -> np.ndarray:
        """
        Create a soft blending mask for natural face integration
        
        Args:
            shape: Shape of the face region
            
        Returns:
            Binary mask with smooth edges
        """
        h, w = shape
        mask = np.zeros((h, w), dtype=np.uint8)
        
        # Create a circle mask in the center of the face region
        center_x, center_y = w // 2, h // 2
        radius = min(w, h) // 2
        
        # Draw filled circle
        cv2.circle(mask, (center_x, center_y), radius, 255, -1)
        
        # Apply Gaussian blur to soften edges
        kernel_size = max(5, min(w, h) // 10)
                
        if kernel_size % 2 == 0:  # Make sure kernel size is odd
            kernel_size += 1
        
        mask = cv2.GaussianBlur(mask, (kernel_size, kernel_size), 0)
        
        return mask
    
    def _manual_blend(self, target_image: np.ndarray, source_face: np.ndarray, 
                     tx: int, ty: int, tw: int, th: int) -> np.ndarray:
        """
        Manual blending when seamless cloning fails
        
        Args:
            target_image: Original target image
            source_face: Source face to blend
            tx, ty: Top-left coordinates of target face region
            tw, th: Width and height of target face region
            
        Returns:
            Blended image
        """
        result = target_image.copy()
        
        # Create gradient mask for smooth blending
        mask = self._create_blending_mask(source_face.shape[:2])
        
        # Normalize mask to [0, 1] range
        norm_mask = mask.astype(float) / 255.0
        
        # Expand mask to 3 channels
        norm_mask = np.stack([norm_mask] * 3, axis=2)
        
        # Blend the regions
        blended_region = (
            source_face * norm_mask + 
            result[ty:ty+th, tx:tx+tw] * (1 - norm_mask)
        ).astype(np.uint8)
        
        result[ty:ty+th, tx:tx+tw] = blended_region
        
        return result