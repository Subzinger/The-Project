import pygame
import math
import sys
import numpy as np
import pyaudio
import struct

# Configuration
WINDOW_SIZE = (1000, 900) # Increased height for controls
BACKGROUND_COLOR = (5, 5, 8)     # Deep space blue/black, slightly lighter for contrast with glow
POINT_COLOR = (0, 255, 255)      # Cyan/Electric Blue for Matrix
CENTER_COLOR = (255, 215, 0)     # Gold for Sovereign
LINE_COLOR = (100, 100, 100)     # Lighter Grey for AA lines
TEXT_COLOR = (200, 200, 200)
FPS = 60

# Audio Config
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100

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
        # Clamp mouse_x to slider bounds
        x = max(self.rect.left, min(mouse_x, self.rect.right))
        # Normalize 0-1
        norm = (x - self.rect.left) / self.rect.width
        # Map to value range
        self.val = self.min_val + (self.max_val - self.min_val) * norm

    def draw(self, screen, font):
        # Draw Label
        if font:
            label_surf = font.render(f"{self.label}: {self.val:.2f}", True, TEXT_COLOR)
            screen.blit(label_surf, (self.rect.x, self.rect.y - 20))
        
        # Draw Background Line
        pygame.draw.rect(screen, (50, 50, 50), self.rect, border_radius=5)
        
        # Draw Fill
        norm = (self.val - self.min_val) / (self.max_val - self.min_val)
        fill_width = int(self.rect.width * norm)
        fill_rect = pygame.Rect(self.rect.x, self.rect.y, fill_width, self.rect.height)
        pygame.draw.rect(screen, (0, 200, 255), fill_rect, border_radius=5) # Cyan handle
        
        # Draw Handle
        handle_x = self.rect.x + fill_width
        pygame.draw.circle(screen, (255, 255, 255), (handle_x, self.rect.centery), 8)


class AudioAnalyzer:
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        self.stream = None
        self.active = False
        self.start_stream()

    def start_stream(self):
        try:
            if self.stream:
                self.stream.close()
            self.stream = self.pa.open(format=FORMAT,
                                       channels=CHANNELS,
                                       rate=RATE,
                                       input=True,
                                       frames_per_buffer=CHUNK)
            self.active = True
            print("Audio Stream Started")
        except Exception as e:
            print(f"Audio Start Error: {e}")
            self.active = False
            
    def get_audio_data(self):
        if not self.active:
            # Try to restart occasionally?
            return 0, 0, 0 
            
        try:
            # Read non-blocking or handle overflow
            if self.stream.get_read_available() < CHUNK:
                return 0, 0, 0 # Not enough data yet
                
            data = self.stream.read(CHUNK, exception_on_overflow=False)
            
            # Convert to numpy array
            data_int = np.frombuffer(data, dtype=np.int16)
            
            # Check for bad data
            if len(data_int) == 0:
                return 0, 0, 0

            # Normalize
            data_np = data_int / 32768.0
            
            # FFT
            fft_data = np.abs(np.fft.rfft(data_np))
            
            # Frequency bands (approximate)
            # Bass: 0-200Hz, Mid: 200-2000Hz, Treble: 2000Hz+
            
            if len(fft_data) < 50: return 0,0,0 # Safety
            
            bass = np.mean(fft_data[:5]) * 4        # Boost bass
            mid = np.mean(fft_data[5:50]) * 3
            treble = np.mean(fft_data[50:]) * 4
            
            return bass, mid, treble
        except IOError as e:
            # Input overflowed or other IO error
            # print(f"Audio IO Error (Recovering...): {e}")
            return 0, 0, 0
        except Exception as e:
            print(f"Audio Proc Error: {e}")
            return 0, 0, 0

    def close(self):
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
        self.pa.terminate()

def project_3d(x, y, z, width, height, scale=400):
    """
    Standard weak perspective projection.
    """
    # Prevent div by zero if z is too close
    dist = z + 5
    if dist < 0.1: dist = 0.1
    
    output_x = width / 2 + (x * scale) / dist
    output_y = (height - 100) / 2 + (y * scale) / dist # Adjust center for UI space
    return output_x, output_y

def rotate_point(x, y, z, angle_x, angle_y, angle_z):
    # Rotate X
    new_y = y * math.cos(angle_x) - z * math.sin(angle_x)
    new_z = y * math.sin(angle_x) + z * math.cos(angle_x)
    y, z = new_y, new_z
    
    # Rotate Y
    new_x = x * math.cos(angle_y) - z * math.sin(angle_y)
    new_z = x * math.sin(angle_y) + z * math.cos(angle_y)
    x, z = new_x, new_z
    
    # Rotate Z
    new_x = x * math.cos(angle_z) - y * math.sin(angle_z)
    new_y = x * math.sin(angle_z) + y * math.cos(angle_z)
    x, y = new_x, new_y
    
    return x, y, z

def calculate_za_ni_ka_grid_3d(radius):
    points = []
    
    # 1. The 12 Matrix Points (The Clock) - XY Plane initially
    for i in range(12):
        angle_deg = (360 / 12) * i - 90
        angle_rad = math.radians(angle_deg)
        
        x = radius * math.cos(angle_rad)
        y = radius * math.sin(angle_rad)
        z = 0 # Flat ring initially
        points.append({"id": i+1, "x": x, "y": y, "z": z, "type": "MATRIX"})

    # 2. The 13th Point (The Sovereign Center)
    points.append({
        "id": 13, 
        "x": 0, "y": 0, "z": 0, 
        "type": "SOVEREIGN"
    })
    
    return points

def draw_glowing_circle(surface, color, center, radius, glow_radius=10):
    """ Draws a circle with a glow effect """
    # Draw glow layers
    # Use standard circle for now, but with layers
    # Creating a subsurface for alpha blending per point is expensive in Pygame loop
    # Instead, we draw larger translucent circles
    
    # Outer glow
    target_rect = pygame.Rect(center[0]-radius-glow_radius, center[1]-radius-glow_radius, 
                              (radius+glow_radius)*2, (radius+glow_radius)*2)
    # Just draw increasing circles with low alpha? Only if we have a surface with per-pixel alpha
    # For performance in pure Pygame draw, simple iteration:
    
    r, g, b = color
    # 3 layers of glow
    if radius > 1:
        s = pygame.Surface(((radius+glow_radius)*2, (radius+glow_radius)*2), pygame.SRCALPHA)
        pygame.draw.circle(s, (r, g, b, 50), (radius+glow_radius, radius+glow_radius), radius + glow_radius)
        pygame.draw.circle(s, (r, g, b, 100), (radius+glow_radius, radius+glow_radius), radius + glow_radius/2)
        pygame.draw.circle(s, (r, g, b, 255), (radius+glow_radius, radius+glow_radius), radius)
        surface.blit(s, target_rect.topleft)
    else:
         pygame.draw.circle(surface, color, center, radius)

def lerp(a, b, t):
    return a + (b - a) * t

def main():
    pygame.init()
    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("The Code: The Technician's Method (Audio + 3D)")
    clock = pygame.time.Clock()
    
    # Enable per-pixel alpha for transparency effects if needed
    # screen.set_alpha(None) 
    
    font = None
    try:
        if pygame.font:
            pygame.font.init()
            font = pygame.font.SysFont("Arial", 14)
    except Exception as e:
        print(f"Warning: Font module not available ({e}).")

    audio = AudioAnalyzer()
    
    # UI Sliders
    # X, Y, W, H, Min, Max, Initial, Label
    sliders = [
        Slider(50, 820, 200, 10, 0.0, 5.0, 1.0, "Bass Reactivity"),
        Slider(300, 820, 200, 10, 0.0, 5.0, 1.0, "Mid Reactivity"),
        Slider(550, 820, 200, 10, 0.0, 5.0, 1.0, "Treble Reactivity"),
        Slider(800, 820, 150, 10, 0.0, 0.1, 0.01, "Base Speed"),
    ]

    # 3D State
    angle_x, angle_y, angle_z = 0, 0, 0
    base_radius = 1.6 # Normalized 3D units

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                 if event.key == pygame.K_ESCAPE:
                     running = False
            
            # Handle sliders
            for s in sliders:
                s.handle_event(event)

        # Get Control Values
        bass_mult = sliders[0].val
        mid_mult = sliders[1].val
        treble_mult = sliders[2].val
        base_speed = sliders[3].val

        # Get Audio
        raw_bass, raw_mid, raw_treble = audio.get_audio_data()
        
        # Apply Multipliers (If mult is 0, value is 0)
        bass = raw_bass * bass_mult
        mid = raw_mid * mid_mult
        treble = raw_treble * treble_mult
        
        # Audio Modifiers
        # Bass expands the ring
        current_radius = base_radius + (bass * 0.5)
        
        # Rotation logic
        # If speed is effectively 0 (base + mid influence), rotate back to 0
        current_rotation_speed = base_speed + (mid * 0.02)
        
        if current_rotation_speed < 0.0001:
            # Lerp angles back to 0
            angle_y = lerp(angle_y, 0, 0.05)
            angle_x = lerp(angle_x, 0, 0.05)
            # Fix floating point jitter near 0
            if abs(angle_y) < 0.001: angle_y = 0
            if abs(angle_x) < 0.001: angle_x = 0
        else:
            angle_y += current_rotation_speed
            angle_x += 0.002 # Gentle tilt always good for 3D effect? Or should this reset too?
            # User wants PERFECT centered clock appearance.
            # If speed is 0, we likely want flat 2D.
            # So angle_x should also go to 0.
            if abs(angle_x) > 0.1: # if we accumulated tilt
                 pass # We handle reset above

        screen.fill(BACKGROUND_COLOR)
        
        # Draw UI Background (Panel)
        pygame.draw.rect(screen, (20, 20, 30), (0, 800, WINDOW_SIZE[0], 100))
        for s in sliders:
            s.draw(screen, font)

        points_3d = calculate_za_ni_ka_grid_3d(current_radius)
        
        projected_points = []
        center_projected = None

        # Transform and Project
        for pt in points_3d:
            # Jitter Z with treble for "vibration" effect
            z_mod = pt["z"]
            if pt["type"] == "MATRIX":
                # Ensure 0 jitter if treble is 0
                if treble > 0.01:
                    z_mod += np.sin(pygame.time.get_ticks() * 0.01 + pt["id"]) * (treble * 0.2)
            
            # Rotate
            px, py, pz = rotate_point(pt["x"], pt["y"], z_mod, angle_x, angle_y, angle_z)
            
            # Perspective projection
            screen_x, screen_y = project_3d(px, py, pz, WINDOW_SIZE[0], WINDOW_SIZE[1], scale=320)
            
            proj_pt = {
                "id": pt["id"],
                "x": screen_x,
                "y": screen_y,
                "z_depth": pz, # Used for sorting or size
                "type": pt["type"]
            }
            projected_points.append(proj_pt)
            if pt["type"] == "SOVEREIGN":
                center_projected = proj_pt

        # Draw Connections (Lines)
        # Draw connections FIRST so points appear on top
        if center_projected:
            for pt in projected_points:
                if pt["type"] == "MATRIX":
                    # Modulate line thickness/color with bass
                    line_width = max(1.0, 1.0 + bass * 5)
                    
                    c_val = int(80 + bass * 120)
                    c_val = min(255, c_val)
                    line_color = (c_val, c_val, c_val) 
                    
                    # Use Anti-Aliased Lines for quality
                    pygame.draw.aaline(screen, line_color, 
                                     (pt["x"], pt["y"]), 
                                     (center_projected["x"], center_projected["y"]))
                    
                    # Connect Neighbors for Ring effect (better 3D visualization)
                    # Find neighbor (id-1 and id+1, handle loop)
                    # This requires finding the projected point of neighbor. 
                    # points list is ordered 1..12. index = id-1.
                    # this pt index is proj_points.index(pt) ? No, we sorted below. 
                    # Let's map by ID first or just use index logic carefully.
                    # Easier: projected_points contains all. 
                    # Matrix points are ids 1-12.
                    pass

        # Draw Orbit Ring (Connecting 1-12)
        # Separate loop for ring to ensure it draws below points
        # Needs unsorted list often, or find by ID
        matrix_projs = [p for p in projected_points if p["type"] == "MATRIX"]
        # Sort by ID to draw lines in order
        matrix_projs.sort(key=lambda p: p["id"])
        
        for i in range(len(matrix_projs)):
            p1 = matrix_projs[i]
            p2 = matrix_projs[(i + 1) % len(matrix_projs)]
            # Draw faint blue ring
            pygame.draw.aaline(screen, (0, 50, 100), (p1["x"], p1["y"]), (p2["x"], p2["y"]))


        # Draw Points
        # Sort by depth (painters algorithm) so far points draw first
        projected_points.sort(key=lambda p: p["z_depth"])

        for pt in projected_points:
            dist_factor = 1.0 / (pt["z_depth"] + 5)
            if dist_factor < 0: dist_factor = 0 # Safety
            
            if pt["type"] == "SOVEREIGN":
                base_size = 12 + (bass * 20) 
                gold_mod = 100 + int(min(155, treble*150))
                color = (255, 215, gold_mod)
            else:
                base_size = 7 + (mid * 5)
                # Color shift
                c_green = 255
                c_blue = 255
                c_red = 0
                if treble > 0.05:
                    c_red = int(min(255, treble * 255))
                    c_green = 255 - int(min(255, treble * 100))
                color = (c_red, c_green, c_blue)

            size = int(base_size * dist_factor * 3) 
            if size < 3: size = 3
            
            # Glow Effect
            draw_glowing_circle(screen, color, (int(pt["x"]), int(pt["y"])), size, glow_radius=int(size/2))
            
            # IDs
            if font and pt["type"] == "MATRIX":
                label = font.render(str(pt["id"]), True, (100, 100, 150))
                screen.blit(label, (pt["x"] + size + 2, pt["y"] - size - 2))

        pygame.display.flip()
        clock.tick(FPS)

    audio.close()
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
