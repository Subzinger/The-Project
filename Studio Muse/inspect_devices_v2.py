try:
    import hid
    print("Layer 1 Import: Success")
except ImportError:
    print("Layer 1 Import: Failed")

def scan():
    print("Scanning...")
    try:
        if hasattr(hid, 'enumerate'):
            devs = hid.enumerate()
            for d in devs:
                print(d)
        else:
            print("Module 'hid' has no 'enumerate' - wrong library installed?")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    scan()
