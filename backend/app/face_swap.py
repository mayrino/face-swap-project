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
    def __init__(self, model_path: Optional[str] = None, use_gpu: bool = True, detection_threshold: float = 0.5,
                 swap_intensity: int = 80, quality: str = 'medium', 
                 enable_face_enhancement: bool = False, preserve_original_colors: bool = True):
        """
        Initialize face swap engine with advanced approach
        Will be extended for video support later
        
        Args:
            model_path: Optional path to face recognition model for better face matching
            use_gpu: Whether to use GPU acceleration if available
            detection_threshold: Face detection confidence threshold (0.1-0.9)
            swap_intensity: Intensity of face swap blending (0-100, default 80)
            quality: Output quality ('low', 'medium', 'high')
            enable_face_enhancement: Whether to apply face enhancement post-processing
            preserve_original_colors: Whether to preserve target face colors
        """
        self.simpler_swapper = SimplifiedFaceSwap()
        self.model_path = model_path
        self.use_gpu = use_gpu
        self.detection_threshold = detection_threshold
        self.swap_intensity = swap_intensity
        self.quality = quality
        self.enable_face_enhancement = enable_face_enhancement
        self.preserve_original_colors = preserve_original_colors
        
        # Quality settings mapping
        self.quality_settings = {
            'low': {'det_size': (320, 320), 'jpeg_quality': 70},
            'medium': {'det_size': (640, 640), 'jpeg_quality': 85},
            'high': {'det_size': (1024, 1024), 'jpeg_quality': 95}
        }
        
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
                # Choose providers and context ID based on GPU setting
                ctx_id = -1  # Default to CPU
                if use_gpu:
                    providers = ['CPUExecutionProvider']
                    if hasattr(rt, 'get_available_providers'):
                        available_providers = rt.get_available_providers()
                        if 'CUDAExecutionProvider' in available_providers:
                            providers = ['CUDAExecutionProvider', 'CPUExecutionProvider']
                            ctx_id = 0
                            print("GPU acceleration enabled: Using CUDA")
                        else:
                            print("GPU acceleration requested but CUDAExecutionProvider not available. Falling back to CPU.")
                else:
                    providers = ['CPUExecutionProvider']
                    print("GPU acceleration disabled: Using CPU only")
                
                self.swapper = insightface.model_zoo.get_model(model_path, providers=providers)
                
                # Initialize analyser separately, but check for local model first
                buffalo_path = os.path.join(models_dir, "buffalo_l")
                
                # Get detection size based on quality setting
                det_size = self.quality_settings.get(self.quality, self.quality_settings['medium'])['det_size']
                
                if os.path.exists(buffalo_path):
                    # Local buffalo_l model exists, use it
                    try:
                        # Initialize FaceAnalysis with the local models directory as root
                        # This prevents downloading to home directory
                        self.analyser = insightface.app.FaceAnalysis(name="buffalo_l", root=os.path.dirname(models_dir))
                        self.analyser.prepare(ctx_id=ctx_id, det_size=det_size, det_thresh=self.detection_threshold)
                        print(f"Successfully loaded local buffalo_l model with det_size={det_size}, det_thresh={self.detection_threshold}, ctx_id={ctx_id}")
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
                        self.analyser.prepare(ctx_id=ctx_id, det_size=det_size, det_thresh=self.detection_threshold)
                        print(f"Successfully loaded buffalo_l model with det_size={det_size}, det_thresh={self.detection_threshold}, ctx_id={ctx_id}")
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
        result = None
        target_face_for_color = None
        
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
                        
                        # Store target face region for color preservation
                        if self.preserve_original_colors:
                            bbox = target_face.bbox.astype(int)
                            x1, y1, x2, y2 = bbox
                            target_face_for_color = target_image[max(0,y1):y2, max(0,x1):x2].copy()
                        
                        # Perform the face swap using the loaded model
                        result = self.swapper.get(
                            target_image, target_face, source_face, paste_back=True
                        )
                        
                        # Apply post-processing based on settings
                        result = self._apply_post_processing(result, target_image, target_face.bbox, target_face_for_color)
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
    
    def _apply_post_processing(self, result: np.ndarray, original_target: np.ndarray, 
                               face_bbox: np.ndarray, original_face_region: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Apply post-processing based on settings: swap_intensity, face_enhancement, color preservation
        
        Args:
            result: The face-swapped image
            original_target: The original target image before swap
            face_bbox: Bounding box of the face [x1, y1, x2, y2]
            original_face_region: Original face region for color preservation
            
        Returns:
            Post-processed image
        """
        if result is None:
            return result
        
        bbox = face_bbox.astype(int)
        x1, y1, x2, y2 = bbox
        h, w = result.shape[:2]
        
        # Clamp coordinates to image bounds
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w, x2), min(h, y2)
        
        # Get the face region from result
        swapped_face = result[y1:y2, x1:x2].copy()
        
        if swapped_face.size == 0:
            return result
        
        # 1. Apply color preservation if enabled
        if self.preserve_original_colors and original_face_region is not None:
            swapped_face = self._preserve_colors(swapped_face, original_face_region)
        
        # 2. Apply face enhancement if enabled
        if self.enable_face_enhancement:
            swapped_face = self._enhance_face(swapped_face)
        
        # 3. Apply swap intensity (blend with original)
        if self.swap_intensity < 100:
            original_face = original_target[y1:y2, x1:x2]
            if original_face.shape == swapped_face.shape:
                alpha = self.swap_intensity / 100.0
                swapped_face = cv2.addWeighted(swapped_face, alpha, original_face, 1 - alpha, 0)
        
        # Put the processed face back
        result[y1:y2, x1:x2] = swapped_face
        
        return result
    
    def _preserve_colors(self, swapped_face: np.ndarray, original_face: np.ndarray) -> np.ndarray:
        """
        Preserve the color characteristics of the original face in the swapped result
        Uses histogram matching to transfer color statistics
        
        Args:
            swapped_face: The swapped face region
            original_face: The original face region
            
        Returns:
            Color-corrected face
        """
        try:
            # Resize original face to match swapped face if needed
            if original_face.shape[:2] != swapped_face.shape[:2]:
                original_face = cv2.resize(original_face, (swapped_face.shape[1], swapped_face.shape[0]))
            
            # Convert to LAB color space for better color transfer
            swapped_lab = cv2.cvtColor(swapped_face, cv2.COLOR_BGR2LAB).astype(np.float32)
            original_lab = cv2.cvtColor(original_face, cv2.COLOR_BGR2LAB).astype(np.float32)
            
            # Calculate mean and std for each channel
            for i in range(3):
                swapped_mean, swapped_std = swapped_lab[:, :, i].mean(), swapped_lab[:, :, i].std()
                original_mean, original_std = original_lab[:, :, i].mean(), original_lab[:, :, i].std()
                
                if swapped_std > 0:
                    # Transfer color statistics
                    swapped_lab[:, :, i] = (swapped_lab[:, :, i] - swapped_mean) * (original_std / swapped_std) + original_mean
            
            # Clip values to valid range
            swapped_lab = np.clip(swapped_lab, 0, 255).astype(np.uint8)
            
            # Convert back to BGR
            result = cv2.cvtColor(swapped_lab, cv2.COLOR_LAB2BGR)
            return result
        except Exception as e:
            print(f"Color preservation failed: {e}")
            return swapped_face
    
    def _enhance_face(self, face: np.ndarray) -> np.ndarray:
        """
        Enhance the face quality with sharpening and detail enhancement
        
        Args:
            face: Face region to enhance
            
        Returns:
            Enhanced face
        """
        try:
            # Apply bilateral filter to smooth while preserving edges
            smoothed = cv2.bilateralFilter(face, 5, 75, 75)
            
            # Create unsharp mask for sharpening
            gaussian = cv2.GaussianBlur(smoothed, (0, 0), 2.0)
            sharpened = cv2.addWeighted(smoothed, 1.5, gaussian, -0.5, 0)
            
            # Apply CLAHE (Contrast Limited Adaptive Histogram Equalization) for better contrast
            lab = cv2.cvtColor(sharpened, cv2.COLOR_BGR2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            
            # Blend with original to avoid over-processing
            result = cv2.addWeighted(enhanced, 0.7, face, 0.3, 0)
            return result
        except Exception as e:
            print(f"Face enhancement failed: {e}")
            return face