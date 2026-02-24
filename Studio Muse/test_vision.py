import cv2
import ollama
import base64
import time

VISION_MODELS = ["moondream:1.8b", "huihui_ai/gemma3n-abliterated:e2b-fp16"]

def capture_frame(camera_index):
    print(f"📸 Opening camera (Index {camera_index})...", flush=True)
    cap = cv2.VideoCapture(camera_index)
    
    if not cap.isOpened():
        print(f"❌ Failed to open camera {camera_index}.", flush=True)
        return None

    # Warm up camera
    print("📸 Camera opened! Warming up...", flush=True)
    time.sleep(2)
    
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print("❌ Failed to capture valid frame.", flush=True)
        return None
        
    print("✅ Frame captured successfully!", flush=True)
        
    # Encode to JPEG
    _, buffer = cv2.imencode('.jpg', frame)
    jpg_as_text = base64.b64encode(buffer).decode('utf-8')
    return jpg_as_text

def analyze_image(image_data):
    for model in VISION_MODELS:
        print(f"🧠 Sending visual data to {model}...", flush=True)
        try:
            response = ollama.chat(model=model, messages=[
                {
                    'role': 'user',
                    'content': 'Describe this image in detail. What do you see?',
                    'images': [image_data]
                }
            ])
            print(f"\n✅ Success with {model}!")
            print(f"👁️  Vision Result: {response['message']['content']}")
            return model
        except Exception as e:
            print(f"❌ Failed with {model}: {e}")
    return None

if __name__ == "__main__":
    # Default to index 0 for now, will parameterize later
    img = capture_frame(0)
    if img:
        analyze_image(img)
