"""
Script to download pre-trained models for face swapping
"""
import os
import requests
from pathlib import Path


def download_model(url: str, dest_path: str):
    """
    Download a model from the given URL to the destination path
    """
    print(f"Downloading model from {url} to {dest_path}")
    
    try:
        # Create directory if it doesn't exist
        Path(dest_path).parent.mkdir(parents=True, exist_ok=True)
        
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        print(f"Successfully downloaded model to {dest_path}")
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"Network error occurred while downloading {url}: {e}")
        return False
    except IOError as e:
        print(f"File system error occurred while saving {dest_path}: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error occurred while downloading {url}: {e}")
        return False
    finally:
        print(f"Finished attempting to download {Path(dest_path).name}")
        print(f"If download failed, you may need to manually download the model.")
        print(f"Manual download sources:")
        print(f"  - Official GitHub: https://github.com/neuralchen/SimSwap")
        print(f"  - Alternative: https://github.com/neuralchen/SimSwap/releases")
        print(f"  - Model file: inswapper_128.onnx")
        print(f"  - Expected location after download: {dest_path}")
        print("")


def main():
    """
    Main function to download all required models
    """
    models_dir = "models"
    
    # Create models directory if it doesn't exist
    os.makedirs(models_dir, exist_ok=True)
    
    # SimSwap inswapper model
    simswap_model_url = "https://github.com/neuralchen/SimSwap/releases/download/1.0/inswapper_128.onnx"
    simswap_model_path = os.path.join(models_dir, "inswapper_128.onnx")
    
    # Buffalo_l model pack for face detection and analysis
    buffalo_model_url = "https://github.com/deepinsight/insightface/releases/download/v0.7/buffalo_l.zip"
    buffalo_model_path = os.path.join(models_dir, "buffalo_l.zip")
    
    print("Starting model downloads...")
    print(f"Models directory: {models_dir}")
    print()
    
    # Download SimSwap model
    if not os.path.exists(simswap_model_path):
        print(f"Downloading SimSwap model: {simswap_model_url}")
        print(f"Download location: {simswap_model_path}")
        success = download_model(simswap_model_url, simswap_model_path)
        if success:
            print(f"Model {simswap_model_path} downloaded successfully!")
        else:
            print(f"Model {simswap_model_path} download failed!")
            print(f"You may need to manually download the model from:")
            print(f"  - {simswap_model_url}")
            print(f"  - Or visit: https://github.com/neuralchen/SimSwap/releases")
    else:
        print(f"Model {simswap_model_path} already exists, skipping download.")
    
    print()
    
    # Download Buffalo_l model pack
    if not os.path.exists(buffalo_model_path):
        print(f"Downloading Buffalo_l model pack: {buffalo_model_url}")
        print(f"Download location: {buffalo_model_path}")
        success = download_model(buffalo_model_url, buffalo_model_path)
        if success:
            # Extract the zip file
            try:
                import zipfile
                with zipfile.ZipFile(buffalo_model_path, 'r') as zip_ref:
                    zip_ref.extractall(models_dir)
                print(f"Buffalo_l model pack extracted successfully!")
                # Remove the zip file after extraction
                os.remove(buffalo_model_path)
                print(f"Removed {buffalo_model_path} after extraction")
            except Exception as e:
                print(f"Error extracting buffalo_l model pack: {e}")
        else:
            print(f"Model {buffalo_model_path} download failed!")
            print(f"You may need to manually download the model from:")
            print(f"  - {buffalo_model_url}")
            print(f"  - Or visit: https://github.com/deepinsight/insightface/releases")
    else:
        print(f"Buffalo_l model pack already exists, skipping download.")
    
    print()
    print("Model download process completed.")
    print("Note: If any downloads failed, you may need to manually download the models")
    print("and place them in the correct directories for the face swap to work properly.")


if __name__ == "__main__":
    main()