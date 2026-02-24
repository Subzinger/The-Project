import requests
import base64
import json

AUDIO_FILE = "test_audio.wav"

# Encode audio
with open(AUDIO_FILE, "rb") as f:
    audio_b64 = base64.b64encode(f.read()).decode('utf-8')

API_URL = "http://127.0.0.1:8081/completion" # or /v1/chat/completions depending on server mode

payload = {
    "prompt": "What did you hear?",
    "audio_data": [
        {"data": audio_b64, "id": 1}
    ],
    "n_predict": 128
}
# Alternative for chat
chat_payload = {
    "messages": [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "What is in this audio?"},
                {"type": "audio_url", "audio_url": { "url": f"data:audio/wav;base64,{audio_b64}" }} 
            ]
        }
    ]
}

print("📤 Sending audio request...")
try:
    # Try completion first (native llama.cpp style)
    response = requests.post(API_URL, json=payload)
    print(f"Response Code: {response.status_code}")
    print(f"Response: {response.text}")
except Exception as e:
    print(f"Error: {e}")
