import cv2
import sys

def list_cameras(max_check=5):
    print("🔍 Scanning for cameras...")
    available_cameras = []
    
    for i in range(max_check):
        print(f"   Checking index {i}...", end=" ", flush=True)
        try:
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    print(f"✅ Found! ({w}x{h})")
                    available_cameras.append({"index": i, "res": f"{w}x{h}"})
                else:
                    print(f"❌ Opened but no frame (Permission issue?)")
            else:
                print("❌ Not found/Busy")
            cap.release()
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n" + "="*30)
    if not available_cameras:
        print("❌ NO CAMERAS FOUND.")
        print("🔧 TROUBLESHOOTING:")
        print("1. Allow 'Terminal' or 'VSCode' to access Camera in System Settings > Privacy & Security.")
        print("2. Ensure cameras are plugged in.")
        print("3. Restart Terminal after granting permission.")
    else:
        print(f"✨ Found {len(available_cameras)} usable cameras:")
        for cam in available_cameras:
            print(f"   🎥 Index {cam['index']} ({cam['res']})")
    print("="*30)

if __name__ == "__main__":
    list_cameras()
