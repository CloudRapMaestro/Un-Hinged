#!/usr/bin/env python3
"""
Demo Mode - Watch user and learn their exact gestures
Run this to have the bot observe your manual interactions
"""

import json
import time
from datetime import datetime
from helper_functions import connect_device_remote, get_screen_resolution, capture_screenshot

def watch_and_learn():
    """
    Demo mode - bot watches you interact and learns your gestures
    """
    print("\n" + "="*60)
    print("DEMO MODE - Bot Will Watch You!")
    print("="*60)
    
    # Connect
    print("\nConnecting to BlueStacks...")
    device = connect_device_remote("127.0.0.1:5555")
    
    if not device:
        print("❌ Failed to connect!")
        return
    
    print("✅ Connected!")
    
    width, height = get_screen_resolution(device)
    print(f"📱 Screen: {width}x{height}")
    
    # Load existing library
    try:
        with open("gesture_library.json", 'r') as f:
            library = json.load(f)
    except:
        library = {
            "heart": {"x": 532, "y": 655, "success_count": 0, "fail_count": 0, "confidence": 0, "last_10_successful": []},
            "send": {"x": 288, "y": 675, "success_count": 0, "fail_count": 0, "confidence": 0, "last_10_successful": []},
            "scroll_reveal_send": {"start_y": 614, "end_y": 512, "duration_ms": 200, "success_count": 0, "confidence": 0}
        }
    
    print("\n" + "-"*60)
    print("INSTRUCTIONS:")
    print("-"*60)
    print("1. Open Hinge on a profile")
    print("2. I'll take before/after screenshots when you click")
    print("3. Manually perform each gesture when prompted")
    print("4. I'll learn the EXACT positions you use!")
    print("-"*60)
    
    input("\n✋ Press ENTER when ready...")
    
    # Learn heart button
    print("\n📍 STEP 1: I'll watch you click the HEART button")
    print("   Take a moment to find the heart button...")
    input("✋ Press ENTER, then click the HEART within 3 seconds...")
    
    # Take screenshot before click
    print("   📸 Taking before screenshot...")
    capture_screenshot(device, "demo_before_heart")
    time.sleep(0.5)
    
    # Get screen bounds to estimate click from screen change
    print("   👀 Watching for 3 seconds... CLICK THE HEART NOW!")
    time.sleep(3)
    
    # Take screenshot after
    print("   📸 Taking after screenshot...")
    capture_screenshot(device, "demo_after_heart")
    time.sleep(0.5)
    
    # Simple estimation - ask user to confirm position
    print("\n   What position did you click?")
    try:
        heart_x = int(input(f"     Heart X (0-{width}): "))
        heart_y = int(input(f"     Heart Y (0-{height}): "))
        
        # Add to library as a successful demonstration
        library["heart"]["x"] = heart_x
        library["heart"]["y"] = heart_y
        library["heart"]["last_10_successful"].append([heart_x, heart_y])
        library["heart"]["last_10_successful"] = library["heart"]["last_10_successful"][-10:]
        library["heart"]["success_count"] += 1
        
        print(f"   ✅ Learned heart position: ({heart_x}, {heart_y})")
    except ValueError:
        print("   ⚠️  Invalid input, keeping previous position")
    
    
    # Learn send button
    print("\n📍 STEP 2: AI will generate message, you click SEND")
    
    # Get profile info and generate message
    print("   📸 Taking profile screenshot...")
    capture_screenshot(device, "demo_profile")
    time.sleep(0.5)
    
    from helper_functions import extract_text_from_image, generate_comment, input_text
    
    try:
        profile_text = extract_text_from_image("images/demo_profile.png")
        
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
        
        print(f"\n   🤖 Generating AI message for {profile_name}...")
        message = generate_comment(profile_text, profile_name)
        
        if message:
            print(f"\n   💬 Generated message:")
            print(f"      \"{message}\"\n")
            
            # Type the message
            print("   ⌨️  Typing message into Hinge...")
            input_text(device, message)
            time.sleep(1.0)
            print("   ✅ Message typed!")
        else:
            print("   ⚠️  Could not generate message")
    except Exception as e:
        print(f"   ⚠️  Message generation failed: {e}")
    
    print("\n   Now I'll watch you click SEND PRIORITY LIKE")
    input("   ✋ Press ENTER, then click SEND within 3 seconds...")
    
    print("   📸 Taking before screenshot...")
    capture_screenshot(device, "demo_before_send")
    time.sleep(0.5)
    
    print("   👀 Watching for 3 seconds... CLICK SEND NOW!")
    time.sleep(3)
    
    print("   📸 Taking after screenshot...")
    capture_screenshot(device, "demo_after_send")
    time.sleep(0.5)
    
    print("\n   What position did you click?")
    try:
        send_x = int(input(f"     Send X (0-{width}): "))
        send_y = int(input(f"     Send Y (0-{height}): "))
        
        library["send"]["x"] = send_x
        library["send"]["y"] = send_y
        library["send"]["last_10_successful"].append([send_x, send_y])
        library["send"]["last_10_successful"] = library["send"]["last_10_successful"][-10:]
        library["send"]["success_count"] += 1
        
        print(f"   ✅ Learned send position: ({send_x}, {send_y})")
    except ValueError:
        print("   ⚠️  Invalid input, keeping previous position")
    
    # Save library
    print("\n💾 Saving learned gestures...")
    with open("gesture_library.json", 'w') as f:
        json.dump(library, f, indent=2)
    
    print("\n" + "="*60)
    print("✅ LEARNING COMPLETE!")
    print("="*60)
    print("\nLearned from your demonstration:")
    print(f"  Heart: ({library['heart']['x']}, {library['heart']['y']})")
    print(f"  Send:  ({library['send']['x']}, {library['send']['y']})")
    print("\nThe bot will now use YOUR exact positions!")
    print("Run the normal bot and it will blend your demo with its learning!")
    print("="*60)

if __name__ == "__main__":
    watch_and_learn()
