# app/main.py

import asyncio
import time
import os
import json
import openai
import cv2
import uuid
from dotenv import load_dotenv
from multiprocessing import Process, freeze_support, set_start_method
from ppadb.client import Client as AdbClient

# Import your prompt engine weight updater
from prompt_engine import update_template_weights
from config import OPENAI_API_KEY

# Import your existing helper functions
from helper_functions import (
    connect_device,
    connect_device_remote,
    get_screen_resolution,
    open_hinge,
    swipe,
    capture_screenshot,
    extract_text_from_image,  # If you want to keep your original OCR or unify with text_analyzer
    do_comparision,
    find_icon,
    generate_comment,  # If you're using the advanced prompt_engine, you can rename or unify
    tap,
    input_text,
)

# Import adaptive learning system
from adaptive import adaptive_click, adaptive_scroll, verify_overlay_appeared, verify_profile_advanced

# Import data store logic for success-rate tracking
from data_store import (
    store_generated_comment,
    store_feedback,
    calculate_template_success_rates,
)

openai.api_key = OPENAI_API_KEY


# async def main():
def main():
    device = connect_device_remote(os.getenv("DEVICE_IP", "127.0.0.1:5555"))
    # device = connect_device("127.0.0.1")
    if not device:
        return

    width, height = get_screen_resolution(device)
    if width > height:
        print("\n!!! WARNING: BlueStacks is in LANDSCAPE mode (width > height).")
        print("!!! The bot works best in PORTRAIT mode (e.g., 1080x1920).")
        print("!!! Please switch BlueStacks to Portrait in Settings > Display.\n")

    # Load calibrated positions if available
    positions_file = "positions.json"
    calibrated_positions = None
    
    if os.path.exists(positions_file):
        try:
            with open(positions_file, 'r') as f:
                calibrated_positions = json.load(f)
            print(f"✅ Loaded calibrated positions from {positions_file}")
            print(f"   Heart: ({calibrated_positions['heart_x']}, {calibrated_positions['heart_y']})")
            print(f"   Send:  ({calibrated_positions['send_x']}, {calibrated_positions['send_y']})")
        except Exception as e:
            print(f"⚠️  Could not load positions file: {e}")
            print("   Using default coordinate-based detection")
    else:
        print(f"ℹ️  No calibration file found. Run 'python calibrate.py' to calibrate button positions.")
        print("   Using default coordinate-based detection for now.")

    # Swiping from bottom-middle to top-middle (scrolling down the profile)
    x1_swipe = int(width * 0.5)
    x2_swipe = x1_swipe
    y1_swipe = int(width * 0.8)
    y2_swipe = int(height * 0.2)
    
    # Button locations - use calibrated positions if available, otherwise use defaults
    if calibrated_positions:
        x_select_like_button_approx = calibrated_positions['heart_x']
        y_select_like_button_approx = calibrated_positions['heart_y']
        x_send_like_button = calibrated_positions['send_x']
        y_send_like_button = calibrated_positions['send_y']
    else:
        # Default calculated positions
        x_select_like_button_approx = int(width * 0.90)
        y_select_like_button_approx = int(height * 0.70)
        x_send_like_button = int(width * 0.5)
        y_send_like_button = int(height * 0.88)
    
    x_dislike_button_approx = int(width * 0.15)
    y_dislike_button_approx = int(height * 0.85)
    y_send_like_button = int(height * 0.5)

    # Load sample images for matching criteria (like/dislike)
    like_images = [
        cv2.imread(path) for path in ["images/like2.jpeg"] if os.path.exists(path)
    ]
    dislike_images = [
        cv2.imread(path) for path in ["images/dislike.jpeg"] if os.path.exists(path)
    ]

    open_hinge(device=device)
    print("Waiting for Hinge to load...")
    time.sleep(8)

    previous_profile_text = ""

    # Optionally, run once at the start: recalc success rates & update template weights
    success_rates = calculate_template_success_rates()
    update_template_weights(success_rates)

    start_time = time.time()
    duration_minutes = 60
    end_time = start_time + (duration_minutes * 60)
    
    print(f"🚀 Starting automation for {duration_minutes} minutes...")
    
    while time.time() < end_time:
        # Calculate time remaining
        mins_remaining = int((end_time - time.time()) / 60)
        print(f"⏰ Time remaining: {mins_remaining} minutes")
        # Take screenshot FIRST (before swiping)
        screenshot_path = capture_screenshot(device, "screen")

        # OCR for text extraction
        current_profile_text = extract_text_from_image(screenshot_path).strip()
        if not current_profile_text:
            print("Warning: OCR returned empty text.")

        profile_image = cv2.imread(screenshot_path)

        # Compare with sample images
        match_like = do_comparision(profile_image, like_images)
        match_dislike = do_comparision(profile_image, dislike_images)

        print("Calculated scores => Like:", match_like, "Dislike:", match_dislike)

        # Find the heart button using image template matching
        x_select_like_button, y_select_like_button = find_icon(
            screenshot_path,
            "images/heart1.png",
            threshold=0.7,
            min_matches=8,
            approx_x=x_select_like_button_approx,
            approx_y=y_select_like_button_approx,
            margin_x=300,
            margin_y=300
        )

        # Decision-making logic: Like EVERYTHING (template matching disabled)
        # Set to True to like all profiles regardless of match scores
        should_like = True  # Change to False to re-enable template matching
        
        if (
            should_like
            and x_select_like_button is not None
            and y_select_like_button is not None
        ):
            # Skip name extraction as requested - rely on generic/profile-based messaging
            profile_name = "there"
            print("👤 Using generic name assignment.")
            
            # Generate a comment using Sparx AI
            generated_msg = generate_comment(current_profile_text, profile_name)
            
            # Fallback if generation failed or returned nothing
            if not generated_msg:
                generated_msg = "hey, you seem interesting"
            
            comment = generated_msg
            print(f"Generated Comment: {comment}")

            # Create a comment_id to track feedback
            comment_id = str(uuid.uuid4())

            # Optionally store the generated comment for analytics
            store_generated_comment(
                comment_id=comment_id,
                profile_text=current_profile_text,
                generated_comment=comment,
                style_used="unknown",
            )

            # Tap Like (opens the like overlay with comment box) - USING ADAPTIVE LEARNING
            success, pos_used = adaptive_click(
                device, 
                "heart", 
                verify_fn=verify_overlay_appeared
            )
            
            if not success:
                print("⚠️  Heart click failed even after retries, skipping profile")
                continue
            
            print(f"Like tapped at: {pos_used}")
            
            # Wait for overlay to fully load
            print("⏳ Waiting for overlay to load...")
            time.sleep(2.5)  # Plenty of time for overlay
            
            # Ensure the comment box is focused by clicking a bit above center
            # (Hinge comment overlay box is usually in the middle-top half)
            comment_box_x = int(width * 0.5)
            comment_box_y = int(height * 0.45) # 45% down
            print(f"🖱️  Focusing comment box at ({comment_box_x}, {comment_box_y})")
            tap(device, comment_box_x, comment_box_y)
            time.sleep(0.5)
            
            # Type the message into the comment box
            # SAFETY CHECK: Ensure we actually have text to type
            clean_check = "".join(c for c in comment if c.isalnum())
            if not clean_check:
                print("⚠️  Comment contained no valid text! Using fallback.")
                comment = "You have a great vibe"
            
            print(f"⌨️  Typing message: '{comment}'")
            input_text(device, comment)
            print(f"✅ Message typed successfully!")
            time.sleep(1.0)
            
            # Removed keyboard dismissal as it was causing the overlay to close
            # ADB text input often doesn't trigger a blocking keyboard on emulators
            time.sleep(1.0)
            
            # Take a screenshot to find the "Send Priority Like" button using OCR
            screenshot_for_button = "send_button_screen"  # Function adds 'images/' and '.png' automatically
            capture_screenshot(device, screenshot_for_button)
            time.sleep(0.3)
            
            # Use OCR to find "Send Priority Like" text
            send_button_found = False
            try:
                import pytesseract
                from PIL import Image
                
                img = Image.open("images/send_button_screen.png")
                # Run OCR to get bounding boxes for text
                ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
                
                # Look for "Send" text (part of "Send Priority Like")
                for i, text in enumerate(ocr_data['text']):
                    if 'send' in text.lower() or 'priority' in text.lower():
                        # Get the center of this text box
                        x = ocr_data['left'][i] + ocr_data['width'][i] // 2
                        y = ocr_data['top'][i] + ocr_data['height'][i] // 2
                        
                        print(f"Found '{text}' at ({x}, {y})")
                        tap(device, x, y)
                        send_button_found = True
                        print(f"Send button tapped at: {x} {y}")
                        break
            except Exception as e:
                print(f"OCR detection failed: {e}")
            
            # Fallback to fixed coordinates if OCR fails
            if not send_button_found:
                # User specified coordinates: 630x, 1250y
                x_send_button = 630
                y_send_button = 1250
                print(f"📍 Trying fallback send button at ({x_send_button}, {y_send_button})")
                tap(device, x_send_button, y_send_button)
                time.sleep(0.5)
                print(f"Send button tapped (fallback)")
            
            # Wait for Hinge to transition to next profile
            time.sleep(3.0)

        else:
            # If same profile text as previous, might be stuck
            if (
                previous_profile_text == current_profile_text
                and current_profile_text != ""
            ):
                print("Dislike (same profile encountered again)")
            else:
                print("Dislike (new profile or no like match)")

            print(
                "Dislike tapped at:", x_dislike_button_approx, y_dislike_button_approx
            )
            tap(device, x_dislike_button_approx, y_dislike_button_approx)
            time.sleep(0.5)

        previous_profile_text = current_profile_text
        
        # Hinge automatically shows the next profile after sending a like
        # So we only need to wait for the screen to settle
        time.sleep(1.0)

    # After processing 10 profiles, re-check success rates, update template weights
    success_rates = calculate_template_success_rates()
    update_template_weights(success_rates)
    print("Final success rates:", success_rates)
    print("Main loop finished.")


def test():
    height = 1080
    width = 2340
    device = connect_device()
    comment = "Hi"

    x_select_comment_button_approx = 540
    y_select_comment_button_approx = 1755

    swipe(device, width * 0.50, height * 0.70, width * 0.55, height * 0.70)
    tap(device, x_select_comment_button_approx, y_select_comment_button_approx)
    # Type the comment
    input_text(device, comment)


if __name__ == "__main__":
    # async run of main
    # Windows fix for multiprocessing
    # freeze_support()
    # set_start_method("spawn", force=True)
    # asyncio.run(main())

    # Test for checking only input text
    # test()

    main()
