import socket
import time
from pythonosc.osc_message_builder import OscMessageBuilder

# OBSBOT OSC Addresses
CMD_PAN_LEFT = "/OBSBOT/WebCam/General/SetGimbalLeft"
CMD_PAN_RIGHT = "/OBSBOT/WebCam/General/SetGimbalRight"
CMD_TILT_UP = "/OBSBOT/WebCam/General/SetGimbalUp"
CMD_TILT_DOWN = "/OBSBOT/WebCam/General/SetGimbalDown"
CMD_ZOOM = "/OBSBOT/WebCam/General/SetZoom" 
CMD_RESET = "/OBSBOT/WebCam/General/Reset"
CMD_TRACKING = "/OBSBOT/WebCam/Tiny/SetAiMode"

SLIP_END = b'\xc0'
SLIP_ESC = b'\xdb'
SLIP_ESC_END = b'\xdc'
SLIP_ESC_ESC = b'\xdd'

class PTZControllerTCP:
    def __init__(self, ip="127.0.0.1", port=16284):
        print(f"🎮 Initializing PTZ Controller (TCP+SLIP) on {ip}:{port}")
        self.ip = ip
        self.port = port
        self.tracking_enabled = False
        self.sock = None
        self._connect()

    def _connect(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(2.0)
            self.sock.connect((self.ip, self.port))
            print("✅ TCP Connected!")
        except Exception as e:
            print(f"❌ TCP Connection Failed: {e}")
            self.sock = None

    def _encode_slip(self, data):
        # Simple SLIP encoding (RFC 1055)
        encoded = bytearray()
        for byte in data:
            if byte == 0xc0:
                encoded.extend(SLIP_ESC + SLIP_ESC_END)
            elif byte == 0xdb:
                encoded.extend(SLIP_ESC + SLIP_ESC_ESC)
            else:
                encoded.append(byte)
        encoded.extend(SLIP_END)
        return bytes(encoded)

    def _send(self, address, value):
        if not self.sock:
            self._connect()
            if not self.sock: return

        try:
            # Build OSC Message
            builder = OscMessageBuilder(address=address)
            builder.add_arg(value)
            msg = builder.build()
            raw_packet = msg.dgram
            
            # SLIP Encode
            packet = self._encode_slip(raw_packet)
            
            # Send
            self.sock.sendall(packet)
                
        except Exception as e:
            print(f"❌ Send Error ({address}): {e}")
            # Try reconnecting once
            self.sock.close()
            self._connect()

    def stop(self):
        """Stops all movement"""
        self._send(CMD_PAN_LEFT, 0)
        self._send(CMD_PAN_RIGHT, 0)
        self._send(CMD_TILT_UP, 0)
        self._send(CMD_TILT_DOWN, 0)

    def pan(self, speed):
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

    def set_tracking(self, enabled):
        val = 1 if enabled else 0
        self._send(CMD_TRACKING, val)
        self.tracking_enabled = enabled
        print(f"   (AI Tracking set to {enabled})")

if __name__ == "__main__":
    ptz = PTZControllerTCP()
    
    print("\n--- PTZ TEST ROUTINE (TCP+SLIP) ---")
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
