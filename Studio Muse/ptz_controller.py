#!/usr/bin/env python3
from pythonosc import udp_client
import time

# OBSBOT OSC Addresses (Based on 2025 definition)
CMD_PAN_LEFT = "/OBSBOT/WebCam/General/SetGimbalLeft"
CMD_PAN_RIGHT = "/OBSBOT/WebCam/General/SetGimbalRight"
CMD_TILT_UP = "/OBSBOT/WebCam/General/SetGimbalUp"
CMD_TILT_DOWN = "/OBSBOT/WebCam/General/SetGimbalDown"
CMD_ZOOM = "/OBSBOT/WebCam/General/SetZoom" 
CMD_RESET = "/OBSBOT/WebCam/General/Reset"
CMD_TRACKING = "/OBSBOT/WebCam/Tiny/SetAiMode"

class PTZController:
    # UDP Implementation
    def __init__(self, ips=["127.0.0.1", "192.168.1.47"], port=16284):
        print(f"🎮 Initializing PTZ Controller (UDP) on {ips}:{port}")
        self.clients = [udp_client.SimpleUDPClient(ip, port) for ip in ips]
        self.tracking_enabled = False

    def _send(self, address, value):
        for client in self.clients:
            try:
                client.send_message(address, value)
            except Exception as e:
                print(f"❌ OSC Error: {e}")

    def stop(self):
        """Stops all movement"""
        self._send(CMD_PAN_LEFT, 0)
        self._send(CMD_PAN_RIGHT, 0)
        self._send(CMD_TILT_UP, 0)
        self._send(CMD_TILT_DOWN, 0)

    def pan(self, speed):
        """
        speed: -100 (Left) to 100 (Right). 0 stops.
        """
        if self.tracking_enabled:
            print("   (Disabling AI Tracking for manual move)")
            self.set_tracking(False)
            
        if speed < 0:
            self._send(CMD_PAN_RIGHT, 0) 
            self._send(CMD_PAN_LEFT, abs(int(speed)))
        elif speed > 0:
            self._send(CMD_PAN_LEFT, 0)
            self._send(CMD_PAN_RIGHT, abs(int(speed)))
        else:
            self._send(CMD_PAN_LEFT, 0)
            self._send(CMD_PAN_RIGHT, 0)

    def tilt(self, speed):
        """
        speed: -100 (Down) to 100 (Up). 0 stops.
        """
        if self.tracking_enabled:
            self.set_tracking(False)
            
        if speed < 0:
            self._send(CMD_TILT_UP, 0)
            self._send(CMD_TILT_DOWN, abs(int(speed)))
        elif speed > 0:
            self._send(CMD_TILT_DOWN, 0)
            self._send(CMD_TILT_UP, abs(int(speed)))
        else:
            self._send(CMD_TILT_UP, 0)
            self._send(CMD_TILT_DOWN, 0)

    def zoom(self, level):
        """
        level: 0-100 (Absolute Zoom)
        """
        self._send(CMD_ZOOM, int(level))

    def reset_position(self):
        self._send(CMD_RESET, 1)

    def set_tracking(self, enabled):
        """
        enabled: True (On) / False (Off)
        """
        val = 1 if enabled else 0
        self._send(CMD_TRACKING, val)
        self.tracking_enabled = enabled
        print(f"   (AI Tracking set to {enabled})")

if __name__ == "__main__":
    # Test Routine
    ptz = PTZController()
    
    print("\n--- PTZ TEST ROUTINE (UDP) ---")
    print("1. Disabling AI Tracking...")
    ptz.set_tracking(False)
    time.sleep(1)
    
    print("2. Testing NOD (Up/Down)...")
    ptz.tilt(40) 
    time.sleep(0.5)
    ptz.tilt(-40) 
    time.sleep(0.5)
    ptz.stop()
    
    print("3. Testing PAN (Left/Right)...")
    ptz.pan(40)
    time.sleep(0.5)
    ptz.pan(-40)
    time.sleep(0.5)
    ptz.stop()
    
    print("4. Re-enabling AI Tracking...")
    ptz.set_tracking(True)
    print("Done. Check cameras.")
