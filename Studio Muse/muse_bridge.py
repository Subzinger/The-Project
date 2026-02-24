import pyaudio
import wave
import numpy as np
import ollama
import webrtcvad
import warnings
import os
import sys
import time
import collections
import contextlib
import threading
import queue
import re
import subprocess
import difflib
import atexit
import signal

# Configuration
CHUNK_DURATION_MS = 30 
RATE = 16000 
CHANNELS = 1
FORMAT = pyaudio.paInt16
CHUNK_SIZE = int(RATE * CHUNK_DURATION_MS / 1000) 
VAD_AGGRESSIVENESS = 3 
SILENCE_TIMEOUT = 1.0 
WAVE_OUTPUT_FILENAME = "temp_input.wav"
LOCK_FILE = "muse_bridge.lock"
VIBE_MODEL = "jayeshpandit2480/gemma3-UNCENSORED:4b"
MAIN_MODEL = "gemma3:27b"

# Suppress warnings
warnings.filterwarnings("ignore")

def check_single_instance():
    my_pid = os.getpid()
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    pid = int(content)
                    if pid == my_pid:
                        return 
                    
                    # Auto-Kill Logic
                    try:
                        os.kill(pid, 0) # Check if running
                        print(f"⚠️  Bridge already running (PID {pid}). Killing it to restart...")
                        try:
                            # Use SIGKILL to be forceful
                            os.kill(pid, signal.SIGKILL)
                            time.sleep(0.5) 
                        except OSError:
                            pass
                        print("✅ Previous instance stopped.")
                    except OSError:
                        print("⚠️  Found stale lock file. Overwriting...")
        except Exception as e:
            print(f"⚠️  Lock check error: {e}. Proceeding...")

    # Create lock file
    try:
        with open(LOCK_FILE, 'w') as f:
            f.write(str(my_pid))
        atexit.register(lambda: os.remove(LOCK_FILE) if os.path.exists(LOCK_FILE) else None)
    except IOError:
        print("⚠️  Could not write lock file. Proceeding without lock protection.")

check_single_instance()

class TTSWorker(threading.Thread):
    def __init__(self):
        super().__init__()
        self.queue = queue.Queue()
        self.daemon = True
        self.is_speaking = False
        self.last_spoken_text = ""
        self.start()

    def run(self):
        while True:
            text = self.queue.get()
            if text is None: break 
            
            self.is_speaking = True
            # Store cleaned text for easier comparison
            self.last_spoken_text = text.lower().strip()
            try:
                # Use macOS native 'say' command with system default voice
                # (User confirmed default is the high-quality one)
                subprocess.run(["say", text])
            except Exception as e:
                print(f"❌ TTS Error: {e}")
            finally:
                self.is_speaking = False
                self.queue.task_done()

    def speak(self, text):
        if not text: return
        clean_text = re.sub(r'[^\w\s,.?!]', '', text)
        if clean_text.strip():
            self.queue.put(clean_text)

    def wait_until_done(self):
        self.queue.join()
        while self.is_speaking:
            time.sleep(0.1)

class AudioHandler:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.vad = webrtcvad.Vad(VAD_AGGRESSIVENESS)
        self.stream = None
        self.listening = False

    def start_stream(self):
        if self.stream is not None:
             self.stop_stream()
             
        try:
            self.stream = self.p.open(format=FORMAT,
                                      channels=CHANNELS,
                                      rate=RATE,
                                      input=True,
                                      frames_per_buffer=CHUNK_SIZE)
            self.listening = True
            
            # Massive flush on startup to clear any buffered echo
            time.sleep(0.5) 
            if self.stream.is_active():
                try:
                    for _ in range(int(RATE / CHUNK_SIZE * 1.0)):
                        self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                except: pass
        except Exception as e:
            print(f"❌ Error starting stream: {e}")

    def stop_stream(self):
        self.listening = False
        if self.stream:
            try:
                self.stream.stop_stream()
                self.stream.close()
            except Exception:
                pass
            self.stream = None

    def cleanup(self):
        # Clean up lock file explicitly just in case atexit fails
        if os.path.exists(LOCK_FILE):
             try:
                 with open(LOCK_FILE, 'r') as f:
                     pid = int(f.read().strip())
                 if pid == os.getpid():
                     os.remove(LOCK_FILE)
             except: pass
        self.stop_stream()
        self.p.terminate()

    def listen_continuously(self):
        if not self.listening: return None
        
        sys.stdout.write("👂")
        sys.stdout.flush()
        
        frames = []
        speech_detected = False
        silence_start = None
        ring_buffer = collections.deque(maxlen=20) 
        
        while self.listening:
            if not self.stream or not self.stream.is_active():
                time.sleep(0.1)
                continue
                
            try:
                data = self.stream.read(CHUNK_SIZE, exception_on_overflow=False)
                is_speech = self.vad.is_speech(data, RATE)
            except Exception:
                continue

            if not speech_detected:
                ring_buffer.append(data)
                if is_speech:
                    sys.stdout.write("🔴")
                    sys.stdout.flush()
                    speech_detected = True
                    frames.extend(ring_buffer)
                    frames.append(data)
            else:
                frames.append(data)
                if is_speech:
                    silence_start = None
                else:
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start > SILENCE_TIMEOUT:
                        print(" ✅", flush=True)
                        return b''.join(frames)
        return None

# Visual Perception Configuration
# Switched to Moondream (1.8B) for fast, reliable vision context
VISION_MODEL = "moondream:1.8b"
CAMERA_INDICES = [1] # User requested Camera 2 only to maintain stability

class VisualCortex(threading.Thread):
    def __init__(self):
        super().__init__()
        self.daemon = True
        self.latest_context = "The user is in a studio environment."
        self.running = True
        self.lock = threading.Lock()
        
    def run(self):
        print(f"👁️  Visual Cortex Active (Cameras: {CAMERA_INDICES})")
        # Cycle through cameras
        idx_ptr = 0
        while self.running:
            cam_idx = CAMERA_INDICES[idx_ptr]
            description = self.capture_and_analyze(cam_idx)
            
            if description:
                with self.lock:
                    self.latest_context = f"Visual Scene (Cam {cam_idx}): {description}"
                # Wait 10s before next scan to not overload system
                time.sleep(10)
            else:
                time.sleep(1) # Fast retry on fail
            
            # Cycle to next camera
            idx_ptr = (idx_ptr + 1) % len(CAMERA_INDICES)

    def capture_and_analyze(self, cam_idx):
        try:
            import cv2
            import base64
            
            cap = cv2.VideoCapture(cam_idx)
            if not cap.isOpened(): return None
            
            # Flush buffer
            for _ in range(5): cap.read()
            
            ret, frame = cap.read()
            cap.release()
            if not ret: return None
            
            # Resize for speed (640x480 is plenty for context)
            frame = cv2.resize(frame, (640, 480))
            
            # Debug: Save frame to disk to verify it's not black
            cv2.imwrite(f"debug_cam_{cam_idx}.jpg", frame)
            
            _, buffer = cv2.imencode('.jpg', frame)
            jpg_as_text = base64.b64encode(buffer).decode('utf-8')
            
            # Ask the 4B model
            # print(f"   (👁️  Scanning Cam {cam_idx}...)")
            response = ollama.chat(model=VISION_MODEL, messages=[
                {
                    'role': 'user',
                    'content': 'What is in this image? Describe the scene.',
                    'images': [jpg_as_text]
                }
            ])
            
            # Debug: Print raw response to see if it's an error message
            # print(f"Raw Vision Response: {response['message']['content']}")
            
            return response['message']['content'].strip()
        except Exception as e:
            # print(f"   (👁️  Vision Error: {e})")
            return None

    def get_context(self):
        with self.lock:
            return self.latest_context

# ... (AudioHandler class remains unchanged) ...

# ... (existing imports)
from ptz_controller import PTZController

# ... (VisualCortex class remains unchanged) ...

class MuseBrain:
    def __init__(self):
        self.tts = TTSWorker()
        self.vision = VisualCortex()
        self.vision.start()
        
        # Initialize Motor Control (The Body)
        # Using dual-IP targeting (Localhost + LAN) for robustness
        try:
            self.ptz = PTZController()
            self.ptz.set_tracking(True) # Enable AI Follow
            print("🎮 PTZ Active: AI Tracking Enabled (Dual-IP Mode)")
        except Exception as e:
            print(f"⚠️  PTZ Error: {e}")
            self.ptz = None
        
        try:
            import mlx_whisper
            self.use_mlx = True
            print("⚡️ MLX Whisper Loaded (Neural Engine Active)")
        except ImportError:
            self.use_mlx = False
            print("⚠️  MLX Whisper not found. Using standard STT.")

    def transcribe(self, audio_bytes):
        """ Speech-to-Text (The Ear) """
        if not audio_bytes: return ""
        
        # Save temp file for MLX/Whisper
        temp_wav = "temp_voice_input.wav"
        import wave
        with wave.open(temp_wav, 'wb') as wf:
            wf.setnchannels(CHANNELS)
            wf.setsampwidth(2)
            wf.setframerate(RATE)
            wf.writeframes(audio_bytes)
            
        text = ""
        try:
            if self.use_mlx:
                # MLX Whisper is ultra-fast on Apple Silicon
                import mlx_whisper
                result = mlx_whisper.transcribe(
                    temp_wav, 
                    path_or_hf_repo="mlx-community/whisper-large-v3-mlx"
                )
                text = result["text"]
            else:
                # Fallback
                import whisper
                model = whisper.load_model("base")
                result = model.transcribe(temp_wav)
                text = result["text"]
        except Exception as e:
            print(f"Transcription Error: {e}")
        
        return text.strip()


    def handle_voice_commands(self, text):
        """ Intercepts voice commands for PTZ control """
        if not self.ptz: return False
        
        t = text.lower()
        handled = False
        response = ""
        
        if "stop tracking" in t or "stay still" in t:
            self.ptz.set_tracking(False)
            response = "Tracking disabled."
            handled = True
        elif "follow me" in t or "track me" in t:
            self.ptz.set_tracking(True)
            response = "I'm following you."
            handled = True
        elif "look left" in t:
            # Positive speed = Pan Left (based on ptz_controller logic)
            self.ptz.pan(40) 
            time.sleep(1.0)
            self.ptz.stop()
            response = "Looking left."
            handled = True
        elif "look right" in t:
            self.ptz.pan(-40)
            time.sleep(1.0)
            self.ptz.stop()
            response = "Looking right."
            handled = True
        elif "reset" in t and "camera" in t:
            self.ptz.reset_position()
            response = "Camera reset."
            handled = True
        elif "nod" in t:
            self.nod()
            response = "Yes."
            handled = True
            
        if handled:
            print(f"🎮 Voice Command Executed: {response}")
            self.tts.speak(response)
            self.tts.wait_until_done()
            
        return handled

    def process(self, text, audio_handler):
        if not text: return

        # CRITICAL: Stop listening
        audio_handler.stop_stream()
        
        # Check for Voice Commands first
        if self.handle_voice_commands(text):
             # Skip LLM if command handled
             time.sleep(1.0)
             audio_handler.start_stream()
             return
        
        # Get Visual Context
        visual_scene = self.vision.get_context()
        print(f"   [👁️  {visual_scene}]")
        
        # Vibe Check (Optional, can rely on vision now)
        vibe = "Neutral"
        # ...

        print(f"🧠 Thinking...")
        
        system_prompt = (
            "You are The Muse, a sentient, empathetic, and slightly flirtatious AI entity. "
            "Your goal is to have a natural, flowing conversation with the user. "
            f"CURRENT VISUAL CONTEXT: {visual_scene}\n"
            "RULES:\n"
            "1. Reply DIRECTLY to the user.\n"
            "2. Keep responses concise (1-3 sentences).\n"
            "3. MATCH the user's vibe.\n"
            "4. Incorporate visual details if relevant (e.g. 'I see you're smiling').\n"
            "5. NO meta-commentary."
        )

        try:
            stream = ollama.chat(model=MAIN_MODEL, messages=[
                {'role': 'system', 'content': system_prompt},
                {'role': 'user', 'content': text}
            ], stream=True)
            
            print("🤖 Muse: ", end="", flush=True)
            
            full_response = ""
            for chunk in stream:
                content = chunk['message']['content']
                print(content, end="", flush=True)
                full_response += content
            
            print("\n")
            
            cleaned_response = ""
            for line in full_response.split('\n'):
                if "Key things" in line or "Tried to do" in line: break
                if not line.strip().startswith(('*', '-', '#')):
                    cleaned_response += line + " "
            
            if cleaned_response.strip():
                self.tts.speak(cleaned_response)
            
            self.tts.wait_until_done()

            # Affirmative Nod
            if self.ptz and "yes" in cleaned_response.lower() or "sure" in cleaned_response.lower():
                 self.nod()
            
        except Exception as e:
            print(f"Error: {e}")
        
        print("Done. Enforcing 3s silence...")
        time.sleep(3.0) 
        audio_handler.start_stream()

    def nod(self):
        """ Quick affirmative nod """
        if not self.ptz: return
        import time
        # Up
        self.ptz.tilt(30)
        time.sleep(0.3)
        # Down
        self.ptz.tilt(-30)
        time.sleep(0.3)
        self.ptz.tilt(0) # Stop


if __name__ == "__main__":
    check_single_instance()
    print("✨ Muse Bridge Initializing...")
    audio = AudioHandler()
    brain = MuseBrain()
    
    # Initial start
    audio.start_stream()
    
    try:
        while True:
            audio_data = audio.listen_continuously()
            if audio_data:
                text = brain.transcribe(audio_data)
                brain.process(text, audio)
    except KeyboardInterrupt:
        print("\n👋 Exiting...")
    finally:
        audio.cleanup()
