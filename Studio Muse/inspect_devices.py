import hid

def list_hid_devices():
    print("🔍 Scanning for HID devices (potential camera controllers)...")
    try:
        devices = hid.enumerate()
        obsbot_found = False
        for d in devices:
            manufacturer = d.get('manufacturer_string', '')
            product = d.get('product_string', '')
            vid = d.get('vendor_id', 0)
            pid = d.get('product_id', 0)
            
            # Filter for likely camera devices
            if "OBSBOT" in manufacturer or "OBSBOT" in product or vid == 0x3233: # Remediot (OBSBOT) VID often 0x3233
                print(f"✅ Found OBSBOT Device: {manufacturer} {product}")
                print(f"   VID: {hex(vid)} | PID: {hex(pid)}")
                print(f"   Path: {d.get('path')}")
                print("-" * 30)
                obsbot_found = True
                
        if not obsbot_found:
            print("❌ No explicit 'OBSBOT' HID devices found (Control might be via UVC XU, not HID).")
            
    except Exception as e:
        print(f"Error listing HID devices: {e}")

if __name__ == "__main__":
    list_hid_devices()
