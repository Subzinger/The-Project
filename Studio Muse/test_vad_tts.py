import pyttsx3
import webrtcvad
import pyaudio
import time
import sys
import wave

def test_tts():
    print("🗣️  Testing TTS...")
    try:
        engine = pyttsx3.init()
        engine.say("Systems online. The Muse is listening.")
        engine.runAndWait()
        print("✅ TTS working.")
    except Exception as e:
        print(f"❌ TTS Failed: {e}")

def test_vad():
    print("\n👂 Testing VAD (Speak now)...")
    vad = webrtcvad.Vad(3) # Aggressiveness mode 3
    pa = pyaudio.PyAudio()
    
    # VAD requires 16000Hz, 16bit mono, and specific frame durations (e.g. 30ms)
    RATE = 16000
    CHANNELS = 1
    FORMAT = pyaudio.paInt16
    FRAME_DURATION_MS = 30
    CHUNK = int(RATE * FRAME_DURATION_MS / 1000) # 480 samples for 30ms

    stream = pa.open(format=FORMAT,
                     channels=CHANNELS,
                     rate=RATE,
                     input=True,
                     frames_per_buffer=CHUNK)

    print("  (Press Ctrl+C to stop)")
    try:
        start_time = time.time()
        while time.time() - start_time < 10: # Run for 10 seconds
            frame = stream.read(CHUNK, exception_on_overflow=False)
            is_speech = vad.is_speech(frame, RATE)
            sys.stdout.write("🔴" if is_speech else "S")
            sys.stdout.flush()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"\n❌ VAD Failed: {e}")
    finally:
        stream.stop_stream()
        stream.close()
        pa.terminate()
        print("\n✅ VAD test complete.")

if __name__ == "__main__":
    test_tts()
    test_vad()
