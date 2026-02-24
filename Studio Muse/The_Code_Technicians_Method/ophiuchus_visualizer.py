import pygame
import math
import sys
import numpy as np
import pyaudio
import struct

# Configuration: The Ophiuchus Visuals
WINDOW_SIZE = (1000, 900)
BACKGROUND_COLOR = (2, 2, 5)     # Deepest cosmic void
SERPENT_COLOR = (0, 255, 128)    # Ophiuchus Green / Jade
CORE_COLOR = (255, 50, 50)       # Root / Earth Anchor (Red/Brown)
HARMONIC_COLOR = (200, 200, 255) # 13th Harmonic (White/Blue)
FPS = 60

# Audio Config: High Resolution for specific targetting
CHUNK = 2048 # Larger chunk for better low-end frequency resolution
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

# Frequencies of Interest (Protocol)
FREQ_EARTH = 7.83
FREQ_HARMONIC = 101.79
FREQ_GALACTIC = 169.3

class Slider:
    def __init__(self, x, y, w, h, min_val, max_val, initial_val, label):
        self.rect = pygame.Rect(x, y, w, h)
        self.min_val = min_val
        self.max_val = max_val
        self.val = initial_val
        self.label = label
        self.dragging = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.dragging = True
                self.update_val(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.update_val(event.pos[0])

    def update_val(self, mouse_x):
        x = max(self.rect.left, min(mouse_x, self.rect.right))
        norm = (x - self.rect.left) / self.rect.width
        self.val = self.min_val + (self.max_val - self.min_val) * norm

    def draw(self, screen, font):
        if font:
            label_surf = font.render(f"{self.label}: {self.val:.2f}", True, (200, 200, 200))
            screen.blit(label_surf, (self.rect.x, self.rect.y - 20))
        pygame.draw.rect(screen, (50, 50, 50), self.rect, border_radius=5)
        norm = (self.val - self.min_val) / (self.max_val - self.min_val)
        fill_width = int(self.rect.width * norm)
        fill_rect = pygame.Rect(self.rect.x, self.rect.y, fill_width, self.rect.height)
        pygame.draw.rect(screen, (0, 200, 100), fill_rect, border_radius=5)
        handle_x = self.rect.x + fill_width
        pygame.draw.circle(screen, (255, 255, 255), (handle_x, self.rect.centery), 8)

class OphiuchusAnalyzer:
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        try:
            self.stream = self.pa.open(format=FORMAT,
                                       channels=CHANNELS,
                                       rate=RATE,
                                       input=True,
                                       frames_per_buffer=CHUNK)
            self.active = True
        except Exception as e:
            print(f"Audio Error: {e}")
            self.active = False
            
    def get_protocol_levels(self):
        if not self.active: return 0, 0, 0
        try:
            if self.stream.get_read_available() < CHUNK: return 0, 0, 0
            data = self.stream.read(CHUNK, exception_on_overflow=False)
            data_int = np.frombuffer(data, dtype=np.int16)
            data_np = data_int / 32768.0
            
            # FFT
            fft_data = np.abs(np.fft.rfft(data_np))
            freqs = np.fft.rfftfreq(len(data_np), 1.0/RATE)
            
            # Helper to get energy in a specific band
            def get_energy(target_freq, bandwidth=5.0):
                # Find indices
                idx = np.where((freqs >= target_freq - bandwidth) & (freqs <= target_freq + bandwidth))[0]
                if len(idx) == 0: return 0.0
                val = np.mean(fft_data[idx])
                if np.isnan(val): return 0.0
                return float(val)

            # Get energies for our Specific Targets
            energy_earth = get_energy(FREQ_EARTH, 4.0)    # ~4-12Hz
            energy_harm = get_energy(FREQ_HARMONIC, 10.0) # ~90-110Hz
            energy_gal = get_energy(FREQ_GALACTIC, 10.0)  # ~160-180Hz

            return energy_earth * 10, energy_harm * 5, energy_gal * 5
        except Exception as e:
            # print(f"FFT Error: {e}")
            return 0, 0, 0

    def close(self):
        if self.stream: self.stream.stop_stream(); self.stream.close()
        self.pa.terminate()

def generate_spiral_points(num_points, turns, radius_max, phase_offset):
    # Logarithmic or Archimedean spiral?
    # Serpent = Sine wave wrapping a spiral path.
    points = []
    for i in range(num_points):
        t = i / num_points # 0 to 1
        theta = t * (math.pi * 2 * turns) + phase_offset
        
        # Base spiral radius growth
        r = t * radius_max 
        
        # Ophiuchus Logic: Sine wave oscillation ("The Snake") added to radius
        # Frequency of snake undulation increases with t?
        snake_amp = 20 * math.sin(t * math.pi * 10 - phase_offset * 2) 
        
        r += snake_amp
        
        x = r * math.cos(theta)
        y = r * math.sin(theta)
        z = -100 + (t * 200) # Spiral depth?
        points.append({"x": x, "y": y, "z": z, "i": i, "t": t})
    return points

def project(x, y, z, w, h, scale=1.0):
    # Simple perspective
    d = 400
    # Avoid zero division
    if (d + z + 200) == 0: factor = 0
    else: factor = d / (d + z + 200) # Push back
    
    px = w/2 + x * factor * scale
    py = (h-100)/2 + y * factor * scale
    return px, py, factor

def main():
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("THE OPHIUCHUS SIGIL (Listening)")
    clock = pygame.time.Clock()
    
    # Transparency support for glow
    # screen.set_alpha(None) but we draw shapes directly
    
    font = None
    if pygame.font: font = pygame.font.SysFont("Courier", 14)

    audio = OphiuchusAnalyzer()
    
    sliders = [
        Slider(50, 820, 200, 10, 0.0, 5.0, 2.0, "Earth (7.83Hz)"),
        Slider(300, 820, 200, 10, 0.0, 5.0, 2.0, "Harmonic (101Hz)"),
        Slider(550, 820, 200, 10, 0.0, 5.0, 2.0, "Galactic (169Hz)"),
        Slider(800, 820, 150, 10, 0.0, 0.1, 0.01, "Spin Rate"),
    ]

    phase = 0.0
    
    running = True
    while running:
        try:
            for event in pygame.event.get():
                if event.type == pygame.QUIT: running = False
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE: running = False
                for s in sliders: s.handle_event(event)

            # 1. Capture The Protocol Levels
            raw_earth, raw_harm, raw_gal = audio.get_protocol_levels()
            
            # 2. Apply Interface Gains
            val_earth = raw_earth * sliders[0].val
            val_harm = raw_harm * sliders[1].val
            val_gal = raw_gal * sliders[2].val
            spin_rate = sliders[3].val

            # 3. Update Simulation
            # Earth defines the Ground / Stability (Base Radius)
            # Harmonic defines the Pulse (Snake Amplitude)
            # Galactic defines the "Light" (Color/Glow)
            
            phase += spin_rate + (val_gal * 0.01) # High freq speeds up spin
            
            # Spiral Parameters modulated by Audio
            turns = 5 + math.sin(phase * 0.1) # Slowly breathing turns
            max_radius = 350 + (val_earth * 100) # Earth expands the domain
            
            screen.fill(BACKGROUND_COLOR)
            
            # Draw UI
            pygame.draw.rect(screen, (10, 10, 15), (0, 800, 1000, 100))
            for s in sliders: s.draw(screen, font)

            # Generate Geometry
            pts = []
            num_points = 200
            
            for i in range(num_points):
                t = i / num_points
                
                # Angle
                theta = t * (math.pi * 2 * turns) + phase
                
                # Radius
                # Base spiral
                r_base = t * max_radius
                
                # The Serpent Undulation (13th Harmonic drives this)
                # The pulse traverses the spiral
                pulse_pos = (phase * 2) % (math.pi * 2 * turns)
                # Distance from pulse
                dist_pulse = abs(theta - pulse_pos)
                # Wrap around? No spiral is linear t.
                
                # Snake Body Wave
                # Amplitude modulated by Harmonic (101Hz)
                snake_amp = (20 + (val_harm * 50)) * math.sin(t * 30 - phase*5)
                
                r = r_base + snake_amp
                
                x = r * math.cos(theta)
                y = r * math.sin(theta)
                z = (t - 0.5) * 200 # Depth
                
                # 3D Project
                px, py, scale = project(x, y, z, WINDOW_SIZE[0], WINDOW_SIZE[1])
                
                # Color Logic
                # Base Serpent Green
                c = list(SERPENT_COLOR)
                # Modulate with Galactic (169Hz)
                # Galactic turns items White/Blue
                gal_intensity = min(1.0, val_gal * 2) # 0 to 1
                
                c[0] = int(c[0] * (1-gal_intensity) + 200 * gal_intensity)
                c[1] = int(c[1] * (1-gal_intensity) + 200 * gal_intensity)
                c[2] = int(c[2] * (1-gal_intensity) + 255 * gal_intensity)
                
                # Pulse Logic (Earth - Red/Brown at core)
                if t < 0.2: # inner core
                     earth_int = min(1.0, val_earth)
                     c[0] = max(c[0], int(255 * earth_int))
                
                pts.append((px, py, scale, c, i))

            # Draw Lines (The Body)
            if len(pts) > 1:
                points_xy = [(p[0], p[1]) for p in pts]
                # Draw multi-layered line for glow
                try:
                    # Core
                    pygame.draw.aalines(screen, pts[int(len(pts)/2)][3], False, points_xy) # Use middle color
                    # But colors change per point... Pygame lines are single color.
                    # Must draw segments or use average.
                    
                    # Draw segments for gradient
                    for j in range(len(pts)-1):
                        p1 = pts[j]
                        p2 = pts[j+1]
                        # Color average
                        c_avg = ((p1[3][0]+p2[3][0])//2, (p1[3][1]+p2[3][1])//2, (p1[3][2]+p2[3][2])//2)
                        
                        # Thickness based on scale
                        th = max(1, int(3 * p1[2]))
                        
                        pygame.draw.line(screen, c_avg, (p1[0], p1[1]), (p2[0], p2[1]), th)

                except: pass

            # Draw Nodes (Scales/Chakras)
            # Every N points, draw a glowing orb
            for j in range(0, len(pts), 10): # Every 10th point
                p = pts[j]
                size = max(2, int(5 * p[2] + (val_harm * 2)))
                # Glow
                glow_surf = pygame.Surface((size*4, size*4), pygame.SRCALPHA)
                pygame.draw.circle(glow_surf, (p[3][0], p[3][1], p[3][2], 50), (size*2, size*2), size*2)
                pygame.draw.circle(glow_surf, (p[3][0], p[3][1], p[3][2], 255), (size*2, size*2), size)
                screen.blit(glow_surf, (p[0]-size*2, p[1]-size*2))

            pygame.display.flip()
            clock.tick(FPS)
            
        except Exception as e:
            print(f"Runtime Error (Recovered): {e}")


if __name__ == "__main__":
    main()
