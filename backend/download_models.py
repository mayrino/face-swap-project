"""
Script to download pre-trained models for face swapping
"""
import os
import requests
from pathlib import Path
import sys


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
        
        # Get the total file size from headers
        total_size = int(response.headers.get('content-length', 0))
        
        # Initialize variables for progress tracking
        downloaded_size = 0
        
        with open(dest_path, 'wb') as f:
            # Download in chunks and show progress
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:  # Filter out keep-alive chunks
                    f.write(chunk)
                    downloaded_size += len(chunk)
                    
                    # Calculate and display progress
                    if total_size > 0:
                        percent_complete = (downloaded_size / total_size) * 100
                        progress_bar_length = 50
                        filled_length = int(progress_bar_length * downloaded_size // total_size)
                        bar = '█' * filled_length + '-' * (progress_bar_length - filled_length)
                        
                        # Print progress on the same line (using \r to return to start of line)
                        sys.stdout.write(f"\r[{bar}] {percent_complete:.1f}% ({downloaded_size}/{total_size} bytes)")
                        sys.stdout.flush()
        
        # Print final completion message
        if total_size > 0:
            print(f"\nSuccessfully downloaded model to {dest_path}")
        else:
            print(f"Successfully downloaded model to {dest_path}")
        
        return True
        
    except requests.exceptions.RequestException as e:
        print(f"\nNetwork error occurred while downloading {url}: {e}")
        return False
    except IOError as e:
        print(f"\nFile system error occurred while saving {dest_path}: {e}")
        return False
    except Exception as e:
        print(f"\nUnexpected error occurred while downloading {url}: {e}")
        return False
    finally:
        if total_size > 0:
            print(f"\nFinished attempting to download {Path(dest_path).name}")
        else:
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
    #https://drive.google.com/file/d/1krOLgjW2tAPaqV-Bw4YALz0xT5zlb5HF/view?usp=sharing 
    # 官方备份链接 (Google Drive) ,但需要科学上网，在国内
    # Hugging Face 镜像 也需要科学上网，在国内
    #https://huggingface.co/henryruhs/roop/resolve/main/inswapper_128.onnx 
    
    #access Key :ZP3hFTQfzodZPgLLJpPY
    #Secret Key :V00q47oK7Z6CYCz7CgoaqCbjjmpRqXieApUqXKay
    
    ##适用于 ComfyUI 或者 FaceFusion 插件用户,这里可以下载，
    
    #simswap_model_url = "https://github.com/facefusion/facefusion-assets/releases/download/models-3.0.0/inswapper_128.onnx"
    # 从minio.zhaogemao.com，下载simswap模型
    simswap_model_url = "https://minio.zhaogemao.com:9000/simswap/inswapper_128.onnx"
    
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
            # Extract the zip file to a buffalo_l subdirectory
            try:
                import zipfile
                buffalo_subdir = os.path.join(models_dir, "buffalo_l")
                os.makedirs(buffalo_subdir, exist_ok=True)
                
                with zipfile.ZipFile(buffalo_model_path, 'r') as zip_ref:
                    zip_ref.extractall(buffalo_subdir)
                print(f"Buffalo_l model pack extracted successfully to {buffalo_subdir}!")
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