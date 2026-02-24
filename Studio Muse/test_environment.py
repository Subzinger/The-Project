import pyaudio
import numpy as np
import whisper
import sys

print("Checking environment...")

# Check PyAudio
try:
    p = pyaudio.PyAudio()
    info = p.get_host_api_info_by_index(0)
    numdevices = info.get('deviceCount')
    print(f"✅ PyAudio initialized. Found {numdevices} devices.")
    
    # Check for input device
    input_devices = []
    for i in range(0, numdevices):
        if (p.get_device_info_by_host_api_device_index(0, i).get('maxInputChannels')) > 0:
            input_devices.append(p.get_device_info_by_host_api_device_index(0, i).get('name'))
    
    if input_devices:
        print(f"🎤 Input devices found: {input_devices}")
    else:
        print("❌ No input devices found!")
        
    p.terminate()
except Exception as e:
    print(f"❌ PyAudio error: {e}")

# Check Whisper
try:
    print("⏳ Loading Whisper model to verify install...")
    model = whisper.load_model("base.en")
    print("✅ Whisper model loaded successfully.")
except Exception as e:
    print(f"❌ Whisper error: {e}")

print("Environment check complete.")
