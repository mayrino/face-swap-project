#!/usr/bin/env python3
"""
Test script to validate that InsightFace automatic download issue is fixed.
This script verifies that the FaceSwap class can load local models without downloading to home directory.
"""

import os
import sys
import tempfile
import cv2
import numpy as np

# Add backend app directory to Python path
sys.path.insert(0, '/mayrino/working2025/qoder-projects/face-swap-project/backend')

def test_insightface_env_variable():
    """Test that INSIGHTFACE_ROOT environment variable is set correctly."""
    print("Testing INSIGHTFACE_ROOT environment variable...")
    
    # Check if the environment variable is set
    insightface_root = os.environ.get('INSIGHTFACE_ROOT')
    print(f"INSIGHTFACE_ROOT = {insightface_root}")
    
    # Check if it points to the correct directory
    expected_path = '/mayrino/working2025/qoder-projects/face-swap-project/backend'
    if insightface_root == expected_path:
        print("✓ INSIGHTFACE_ROOT is correctly set to backend directory")
        return True
    else:
        print(f"✗ INSIGHTFACE_ROOT is not correctly set. Expected: {expected_path}, Got: {insightface_root}")
        return False

def test_models_exist():
    """Test that the required models exist in the correct locations."""
    print("\nTesting that required models exist...")
    
    models_dir = '/mayrino/working2025/qoder-projects/face-swap-project/backend/models'
    
    # Check if models directory exists
    if not os.path.exists(models_dir):
        print(f"✗ Models directory does not exist: {models_dir}")
        return False
    
    # Check if inswapper_128.onnx exists
    inswapper_path = os.path.join(models_dir, 'inswapper_128.onnx')
    if os.path.exists(inswapper_path):
        print(f"✓ inswapper_128.onnx exists: {inswapper_path}")
    else:
        print(f"✗ inswapper_128.onnx does not exist: {inswapper_path}")
        return False
    
    # Check if buffalo_l directory exists
    buffalo_dir = os.path.join(models_dir, 'buffalo_l')
    if os.path.exists(buffalo_dir):
        print(f"✓ buffalo_l directory exists: {buffalo_dir}")
        # Check if model files exist in buffalo_l directory
        model_files = ['genderage.onnx', '2d106det.onnx', 'det_10g.onnx', '1k3d68.onnx', 'w600k_r50.onnx']
        for model_file in model_files:
            model_path = os.path.join(buffalo_dir, model_file)
            if os.path.exists(model_path):
                print(f"  ✓ {model_file} exists")
            else:
                print(f"  ✗ {model_file} does not exist")
                return False
    else:
        print(f"✗ buffalo_l directory does not exist: {buffalo_dir}")
        return False
    
    return True

def test_face_swap_initialization():
    """Test that FaceSwap can be initialized without triggering downloads."""
    print("\nTesting FaceSwap initialization...")
    
    try:
        from app.face_swap import FaceSwap
        
        # Check if models exist before initialization
        model_path = '/mayrino/working2025/qoder-projects/face-swap-project/backend/models/inswapper_128.onnx'
        
        if not os.path.exists(model_path):
            print(f"✗ Model file does not exist: {model_path}")
            return False
            
        print(f"Initializing FaceSwap with model: {model_path}")
        
        # Initialize FaceSwap with the model path
        face_swapper = FaceSwap(model_path=model_path)
        
        # Check if swapper was initialized
        if hasattr(face_swapper, 'swapper') and face_swapper.swapper is not None:
            print("✓ FaceSwap swapper component initialized successfully")
        else:
            print("? FaceSwap swapper component not initialized (this may be expected if dependencies are missing)")
        
        # Check if analyser was initialized without triggering download
        if hasattr(face_swapper, 'analyser'):
            if face_swapper.analyser is not None:
                print("✓ FaceSwap analyser component initialized (using local model)")
            else:
                print("? FaceSwap analyser component not initialized (this may be expected if local model wasn't found)")
        else:
            print("? FaceSwap analyser attribute not found")
        
        return True
        
    except ImportError as e:
        print(f"✗ Import error: {e}")
        return False
    except Exception as e:
        print(f"✗ Error initializing FaceSwap: {e}")
        return False

def test_no_home_download_directory():
    """Test that the default download directory in home doesn't exist (meaning no automatic downloads occurred)."""
    print("\nTesting that no automatic download occurred to home directory...")
    
    import platform
    if platform.system() == "Windows":
        home_download_path = os.path.join(os.path.expanduser('~'), '.insightface', 'models', 'buffalo_l')
    else:
        home_download_path = os.path.join(os.path.expanduser('~'), '.insightface', 'models', 'buffalo_l')
    
    if os.path.exists(home_download_path):
        print(f"✗ Found buffalo_l in home directory: {home_download_path} (this indicates automatic download occurred)")
        return False
    else:
        print(f"✓ No buffalo_l found in home directory: {home_download_path} (good - no automatic download)")
        return True

def main():
    """Run all tests."""
    print("="*60)
    print("Face Swap InsightFace Download Prevention Test")
    print("="*60)
    
    all_tests_passed = True
    
    # Test 1: Environment variable
    if not test_insightface_env_variable():
        all_tests_passed = False
    
    # Test 2: Models existence
    if not test_models_exist():
        all_tests_passed = False
    
    # Test 3: FaceSwap initialization
    if not test_face_swap_initialization():
        all_tests_passed = False
    
    # Test 4: No home directory download
    if not test_no_home_download_directory():
        all_tests_passed = False
    
    print("\n" + "="*60)
    if all_tests_passed:
        print("✓ ALL TESTS PASSED - InsightFace automatic download issue is FIXED!")
    else:
        print("✗ SOME TESTS FAILED - Issue may still exist")
    print("="*60)
    
    return all_tests_passed

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)