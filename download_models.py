
import urllib.request
import os
import ssl

# Ignore SSL errors
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx))
opener.addheaders = [('User-agent', 'Mozilla/5.0')]
urllib.request.install_opener(opener)

def download_with_fallback(urls, path, min_size):
    print(f"Target: {path}")
    for url in urls:
        print(f"  Trying {url}...")
        try:
            urllib.request.urlretrieve(url, path)
            size = os.path.getsize(path)
            if size >= min_size:
                print(f"  ✅ Success! ({size} bytes)")
                return True
            else:
                print(f"  ⚠️ Too small ({size} bytes). Next...")
        except Exception as e:
            print(f"  ❌ Error: {e}. Next...")
    
    print("  ⛔ All mirrors failed!")
    return False

# Ensure models dir exists
os.makedirs("models", exist_ok=True)

# 1. Gender Caffemodel
download_with_fallback([
    "https://github.com/GilLevi/AgeGenderDeepLearning/raw/master/gender_net.caffemodel",
    "https://huggingface.co/AjaySharma/genderDetection/resolve/main/gender_net.caffemodel",
    "https://github.com/spmallick/learnopencv/raw/master/AgeGender/gender_net.caffemodel"
], "models/gender_net.caffemodel", 1000000)

# 2. Gender Prototxt
download_with_fallback([
    "https://raw.githubusercontent.com/spmallick/learnopencv/master/AgeGender/gender_deploy.prototxt",
    "https://raw.githubusercontent.com/GilLevi/AgeGenderDeepLearning/master/gender_deploy.prototxt"
], "models/gender_deploy.prototxt", 100)

# 3. Emotion ONNX
download_with_fallback([
    "https://github.com/onnx/models/raw/main/validated/vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx", 
    "https://onnxzoo.blob.core.windows.net/models/opset_8/emotion_ferplus/emotion_ferplus.onnx"
], "models/emotion-ferplus-8.onnx", 100000) # Reduced min size check to 100KB just in case
