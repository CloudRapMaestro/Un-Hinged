#!/usr/bin/env python3
"""
Calibration script with AUTOMATIC touch detection.
Just click the buttons and it watches where you touch!
"""

import json
import time
import re
import subprocess
from datetime import datetime
from helper_functions import connect_device_remote, get_screen_resolution, generate_comment, extract_text_from_image, capture_screenshot

def detect_tap_position(device, timeout=30):
    """
    Monitor ADB getevent and automatically detect the next tap position.
    Returns (x, y) coordinates of the tap.
    """
    print(f"   👀 Watching for your tap... (timeout: {timeout}s)")
    
    # Start getevent in a subprocess
    cmd = f"adb -s {device.serial} shell getevent -l"
    
    start_time = time.time()
    current_x = None
    current_y = None
    touch_down = False
    
    try:
        # Use subprocess to stream getevent output
        process = subprocess.Popen(
            cmd.split(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )
        
        for line in iter(process.stdout.readline, ''):
            # Check timeout
            if time.time() - start_time > timeout:
                print("   ⏱ Timeout - using last detected position")
                break
            
            line = line.strip()
            
            # Parse touch events
            # Example: /dev/input/event1: EV_ABS       ABS_MT_POSITION_X    000003a4
            # Example: /dev/input/event1: EV_ABS       ABS_MT_POSITION_Y    00000580
            
            if 'ABS_MT_POSITION_X' in line or 'ABS_X' in line:
                # Extract X coordinate (hex value)
                match = re.search(r'([0-9a-f]{8})$', line, re.IGNORECASE)
                if match:
                    current_x = int(match.group(1), 16)
            
            elif 'ABS_MT_POSITION_Y' in line or 'ABS_Y' in line:
                # Extract Y coordinate (hex value)
                match = re.search(r'([0-9a-f]{8})$', line, re.IGNORECASE)
                if match:
                    current_y = int(match.group(1), 16)
            
            elif 'BTN_TOUCH' in line and 'DOWN' in line:
                touch_down = True
            
            elif 'BTN_TOUCH' in line and 'UP' in line:
                # Touch released - we have a complete tap!
                if touch_down and current_x is not None and current_y is not None:
                    process.terminate()
                    return (current_x, current_y)
                touch_down = False
            
            # Alternative: detect tap completion from SYN_REPORT after coordinates
            elif 'SYN_REPORT' in line and current_x and current_y and touch_down:
                # Wait a moment to see if this is a tap-up
                time.sleep(0.1)
        
        process.terminate()
        
        # Return the last detected position even if we didn't catch the full tap
        if current_x and current_y:
            return (current_x, current_y)
        
    except Exception as e:
        print(f"   ⚠️  Error monitoring touch: {e}")
    
    return None

def guided_calibration():
    """Interactive calibration with AUTOMATIC touch detection"""
    
    print("\n" + "="*60)
    print("HINGE BOT - AUTO-CALIBRATION MODE")
    print("="*60)
    
    # Connect to device
    print("\nConnecting to BlueStacks...")
    device = connect_device_remote("127.0.0.1:5555")
    
    if not device:
        print("❌ Failed to connect to device!")
        return
    
    print("✅ Connected to device")
    
    # Get screen resolution
    width, height = get_screen_resolution(device)
    print(f"📱 Screen size: {width}x{height}")
    
    print("\n" + "-"*60)
    print("CALIBRATION INSTRUCTIONS:")
    print("-"*60)
    print("1. Open Hinge and navigate to a profile")
    print("2. I'll automatically detect where you tap!")
    print("3. Click the HEART button when ready")
    print("4. I'll generate an AI message")
    print("5. Click 'Send Priority Like'")
    print("6. Done! Positions saved!")
    print("-"*60)
    
    input("\n✋ Press ENTER when you're on a Hinge profile and ready...")
    
    # STEP 1: Auto-detect heart button tap
    print("\n📍 STEP 1: Click the HEART button NOW!")
    
    heart_pos = detect_tap_position(device, timeout=30)
    
    if heart_pos:
        heart_x, heart_y = heart_pos
        print(f"✅ Heart detected at: ({heart_x}, {heart_y})")
    else:
        print("⚠️  Could not detect tap, using default position")
        heart_x = int(width * 0.9)
        heart_y = int(height * 0.7)
        print(f"   Using: ({heart_x}, {heart_y})")
    
    # STEP 2: Generate AI message
    print("\n🤖 Generating AI message...")
    time.sleep(1.5)
    
    # Take screenshot and generate message
    try:
        capture_screenshot(device, "calibration_profile")
        time.sleep(0.5)
        
        profile_text = extract_text_from_image("images/calibration_profile.png")
        
        # Extract name
        profile_name = "there"
        skip_words = {'Height', 'Age', 'Woman', 'Man', 'Straight', 'Gay', 'Typical', 'Sunday'}
        if profile_text:
            words = profile_text.split()
            for word in words[:20]:
                clean_word = word.strip('.,!?()"\'')
                if clean_word and clean_word[0].isupper() and len(clean_word) > 2 and clean_word.isalpha() and clean_word not in skip_words:
                    profile_name = clean_word
                    break
        
        message = generate_comment(profile_text, profile_name)
        if message:
            print(f"\n💬 Generated message:")
            print(f"   \"{message}\"")
            print("\n📝 Type this message into Hinge now, then click Send!")
        else:
            print("📝 Type any message and click Send when ready")
    except Exception as e:
        print(f"Note: Could not generate message ({e})")
        print("📝 Type any message and click Send when ready")
    
    # STEP 3: Auto-detect send button tap
    print("\n📍 STEP 2: Now click 'Send Priority Like'!")
    
    send_pos = detect_tap_position(device, timeout=30)
    
    if send_pos:
        send_x, send_y = send_pos
        print(f"✅ Send button detected at: ({send_x}, {send_y})")
    else:
        print("⚠️  Could not detect tap, using default position")
        send_x = int(width * 0.5)
        send_y = int(height * 0.88)
        print(f"   Using: ({send_x}, {send_y})")
    
    # Save positions
    positions = {
        "heart_x": heart_x,
        "heart_y": heart_y,
        "send_x": send_x,
        "send_y": send_y,
        "screen_width": width,
        "screen_height": height,
        "calibrated_at": datetime.now().isoformat()
    }
    
    print("\n💾 Saving positions to positions.json...")
    with open("positions.json", "w") as f:
        json.dump(positions, f, indent=2)
    
    print("\n" + "="*60)
    print("✅ CALIBRATION COMPLETE!")
    print("="*60)
    print(f"\nSaved positions:")
    print(f"  Heart: ({positions['heart_x']}, {positions['heart_y']})")
    print(f"  Send:  ({positions['send_x']}, {positions['send_y']})")
    print(f"\nThe bot will now use these exact positions!")
    print("="*60)

if __name__ == "__main__":
    guided_calibration()
