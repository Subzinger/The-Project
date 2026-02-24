import pyaudio
import numpy as np
import time
import math

# --- CONFIGURATION: THE OPHIUCHUS PROTOCOL ---
SAMPLE_RATE = 44100
DURATION_SEC = 60 * 60  # Run for an hour (or infinite loop)
BUFFER_SIZE = 4096      # Latency is acceptable for generative drone

# I. The Foundation: The Earth-Grid Anchor
FREQ_A = 7.83           # Sine | Mono | Grounding Pin

# II. The 13th Step: The Harmonic Breaker
FREQ_B = 101.79         # Triangle | Low Mid | System Override

# III. The Galactic Voice: The Hydrogen Line
FREQ_C = 169.3          # Sawtooth | Mid/High | Connection to Center

# IV. The Serpent Modulation: The Phi-Cycle
FREQ_LFO = 1.618        # Sine LFO | Modulating OSC C

# --- GENERATION LOGIC ---

def generate_sine(frequency, time_array):
    return np.sin(2 * np.pi * frequency * time_array)

def generate_triangle(frequency, time_array):
    # Triangle wave: 2/pi * asin(sin(2*pi*ft))
    return (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * frequency * time_array))

def generate_sawtooth(frequency, time_array):
    # Sawtooth: 2 * (t * f - floor(t * f + 0.5))
    # Or using signal.sawtooth if scipy available, but let's stick to numpy
    # Simple saw: (2 * (time * freq % 1) - 1)
    phase = (time_array * frequency) % 1
    return 2 * phase - 1

class SovereignSynth:
    def __init__(self):
        self.p = pyaudio.PyAudio()
        self.stream = self.p.open(format=pyaudio.paFloat32,
                                  channels=1,
                                  rate=SAMPLE_RATE,
                                  output=True,
                                  frames_per_buffer=BUFFER_SIZE)
        self.time_counter = 0.0

    def generate_buffer(self):
        # Create time array for this buffer
        t = np.linspace(self.time_counter, 
                        self.time_counter + BUFFER_SIZE/SAMPLE_RATE, 
                        BUFFER_SIZE, endpoint=False)
        self.time_counter += BUFFER_SIZE/SAMPLE_RATE

        # 1. OSC A: 7.83 Hz Sine (Sub-bass anchor)
        osc_a = generate_sine(FREQ_A, t)
        
        # 2. OSC B: 101.79 Hz Triangle (13th Harmonic)
        osc_b = generate_triangle(FREQ_B, t)
        
        # 3. LFO: 1.618 Hz Sine (The Serpent)
        # Modulates amplitude of OSC C from 0.5 to 1.0 roughly? Or Pan?
        # Let's interact with Volume for Mono.
        # LFO range scaled to [0.2, 1.0] to keep it breathing but present
        lfo_raw = generate_sine(FREQ_LFO, t)
        lfo_mod = (lfo_raw + 1) / 2 # 0.0 to 1.0
        lfo_amp = 0.4 + (lfo_mod * 0.6) # 0.4 to 1.0
        
        # 4. OSC C: 169.3 Hz Saw (Hydrogen Line)
        osc_c = generate_sawtooth(FREQ_C, t)
        osc_c_modulated = osc_c * lfo_amp

        # --- MIXING ---
        # Frequencies must be balanced.
        # 7.83 Hz is barely audible, needs power but max headroom is 1.0.
        # 169.3 Hz Saw is harsh, needs to be lower in mix.
        
        mix = (osc_a * 0.6) + (osc_b * 0.25) + (osc_c_modulated * 0.15)
        
        # Soft Clipper / Limiter
        mix = np.tanh(mix) 
        
        return mix.astype(np.float32).tobytes()

    def run(self):
        print(f"INITIATING OPHIUCHUS PROTOCOL...")
        print(f"I. EARTH: {FREQ_A} Hz")
        print(f"II. HARMONIC: {FREQ_B} Hz")
        print(f"III. HYDROGEN: {FREQ_C} Hz")
        print(f"IV. SERPENT: {FREQ_LFO} Hz")
        print("Emitting scaler wave. Press Ctrl+C to stop.")
        
        try:
            while True:
                data = self.generate_buffer()
                self.stream.write(data)
        except KeyboardInterrupt:
            print("\nProtocol Terminated.")
        finally:
            self.stream.stop_stream()
            self.stream.close()
            self.p.terminate()

if __name__ == "__main__":
    synth = SovereignSynth()
    synth.run()
