"""
Adaptive Gesture Learning System
Self-correcting positioning that learns from successes and failures
"""

import json
import time
import os
from datetime import datetime
from helper_functions import tap, swipe, capture_screenshot, extract_text_from_image

# Gesture library file
GESTURE_FILE = "gesture_library.json"

def load_gesture_library():
    """Load saved gesture library or create default"""
    if os.path.exists(GESTURE_FILE):
        with open(GESTURE_FILE, 'r') as f:
            return json.load(f)
    
    # Default library (Calibrated for 1080x1920)
    return {
        "heart": {
            "x": 988,
            "y": 1223,
            "success_count": 0,
            "fail_count": 0,
            "confidence": 0,
            "last_10_successful": []
        },
        "send": {
            "x": 630,
            "y": 1250,
            "success_count": 0,
            "fail_count": 0,
            "confidence": 0,
            "last_10_successful": []
        },
        "scroll_reveal_send": {
            "start_y": 1400,
            "end_y": 1100,
            "duration_ms": 300,
            "success_count": 0,
            "confidence": 0
        }
    }

def save_gesture_library(library):
    """Save gesture library to file"""
    with open(GESTURE_FILE, 'w') as f:
        json.dump(library, f, indent=2)
    print(f"💾 Gesture library updated")

def verify_overlay_appeared(device):
    """Check if message overlay appeared after heart click"""
    # Wait for UI animation
    time.sleep(2.0)
    screenshot_path = "images/verify_overlay.png"
    capture_screenshot(device, "verify_overlay")
    time.sleep(0.5)
    
    try:
        text = extract_text_from_image(screenshot_path)
        # Hinge overlay indicators
        indicators = ["add", "comment", "priority", "send", "like", "write", "message", "visible"]
        if text:
            text_lower = text.lower()
            # Log the bottom part of the screen where buttons usually are
            print(f"🧐 Scan: ...{text_lower[-100:]}")
            for indicator in indicators:
                if indicator in text_lower:
                    print(f"✅ Overlay confirmed via indicator: '{indicator}'")
                    return True
        
        print("❌ No overlay indicators found in text")
        return False # Honest fail so adaptive system can try offsets!
    except Exception as e:
        print(f"⚠️ Verification error: {e}")
        return False

def verify_profile_advanced(device, previous_text):
    """Check if profile advanced to new person"""
    time.sleep(1.5)
    screenshot_path = "images/verify_advance.png"
    capture_screenshot(device, "verify_advance")
    time.sleep(0.3)
    
    try:
        new_text = extract_text_from_image(screenshot_path)
        # Profile advanced if text content changed significantly
        if new_text and previous_text:
            return new_text != previous_text
        return False
    except:
        return False

def adaptive_click(device, gesture_name, verify_fn=None, radius=25):
    """
    Smart click with auto-correction
    
    Args:
        device: ADB device
        gesture_name: Name in gesture library ("heart" or "send")
        verify_fn: Function to verify click success
        radius: Search radius if click fails (pixels)
    
    Returns:
        (success, position_used)
    """
    library = load_gesture_library()
    gesture = library.get(gesture_name)
    
    if not gesture:
        print(f"❌ Unknown gesture: {gesture_name}")
        return (False, None)
    
    # Try saved position with a double-tap for robustness
    x, y = gesture["x"], gesture["y"]
    print(f"📍 Tapping {gesture_name} at ({x}, {y}) [confidence: {gesture['confidence']}%]")
    
    tap(device, x, y)
    time.sleep(0.1)
    tap(device, x, y) # Quick double-tap
    time.sleep(0.8)
    
    # Verify if provided
    success = True
    if verify_fn:
        success = verify_fn(device)
    
    if success:
        # Success! Record it
        gesture["success_count"] += 1
        gesture["last_10_successful"].append([x, y])
        gesture["last_10_successful"] = gesture["last_10_successful"][-10:]  # Keep last 10
        
        # Update confidence
        total = gesture["success_count"] + gesture["fail_count"]
        gesture["confidence"] = int((gesture["success_count"] / total) * 100) if total > 0 else 0
        
        print(f"✅ {gesture_name} click successful!")
        print(f"📊 Success rate: {gesture['confidence']}% ({gesture['success_count']}/{total})")
        
        # Refine position every 10 successes
        if gesture["success_count"] % 10 == 0 and len(gesture["last_10_successful"]) >= 5:
            avg_x = int(sum(p[0] for p in gesture["last_10_successful"]) / len(gesture["last_10_successful"]))
            avg_y = int(sum(p[1] for p in gesture["last_10_successful"]) / len(gesture["last_10_successful"]))
            
            if (avg_x != gesture["x"] or avg_y != gesture["y"]):
                print(f"🔧 Refining {gesture_name} position: ({gesture['x']}, {gesture['y']}) → ({avg_x}, {avg_y})")
                gesture["x"] = avg_x
                gesture["y"] = avg_y
        
        library[gesture_name] = gesture
        save_gesture_library(library)
        return (True, (x, y))
    
    else:
        # Failed! Try nearby positions
        print(f"❌ {gesture_name} click failed at ({x}, {y})")
        print(f"🔄 Searching in {radius}px radius...")
        
        gesture["fail_count"] += 1
        
        # Try positions in a grid around the failed position
        offsets = [
            (0, -radius), (radius, 0), (0, radius), (-radius, 0),  # Cardinal directions
            (radius, -radius), (radius, radius), (-radius, radius), (-radius, -radius)  # Diagonals
        ]
        
        for dx, dy in offsets:
            try_x = x + dx
            try_y = y + dy
            
            print(f"   Trying ({try_x}, {try_y})...")
            tap(device, try_x, try_y)
            time.sleep(0.1)
            tap(device, try_x, try_y) # Double tap here too
            time.sleep(0.8)
            
            if verify_fn and verify_fn(device):
                print(f"✅ SUCCESS at ({try_x}, {try_y})!")
                print(f"📝 Updating {gesture_name} position")
                
                # Update to successful position
                gesture["x"] = try_x
                gesture["y"] = try_y
                gesture["success_count"] += 1
                gesture["last_10_successful"].append([try_x, try_y])
                gesture["last_10_successful"] = gesture["last_10_successful"][-10:]
                
                # Update confidence
                total = gesture["success_count"] + gesture["fail_count"]
                gesture["confidence"] = int((gesture["success_count"] / total) * 100)
                
                library[gesture_name] = gesture
                save_gesture_library(library)
                return (True, (try_x, try_y))
        
        # All attempts failed
        print(f"❌ Could not find working position for {gesture_name}")
        library[gesture_name] = gesture
        save_gesture_library(library)
        return (False, (x, y))

def adaptive_scroll(device, scroll_name="scroll_reveal_send"):
    """Smart scroll with success tracking"""
    library = load_gesture_library()
    scroll = library.get(scroll_name)
    
    if not scroll:
        print(f"❌ Unknown scroll: {scroll_name}")
        return False
    
    width, height = device.shell("wm size").strip().split()[-1].split('x')
    width, height = int(width), int(height)
    
    start_y = scroll["start_y"]
    end_y = scroll["end_y"]
    duration = scroll["duration_ms"]
    
    print(f"📜 Scrolling ({width//2}, {start_y}) → ({width//2}, {end_y}) [{duration}ms]")
    
    swipe(device, width // 2, start_y, width // 2, end_y, duration)
    scroll["success_count"] += 1
    
    library[scroll_name] = scroll
    save_gesture_library(library)
    
    return True
