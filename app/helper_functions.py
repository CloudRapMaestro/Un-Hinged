from ppadb.client import Client as AdbClient
import time
from PIL import Image
import numpy as np
import cv2
import pytesseract
import openai
from dotenv import load_dotenv
import os
import cv2
import numpy as np

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")


def find_icon(
    screenshot_path,
    template_path,
    approx_x=None,
    approx_y=None,
    margin_x=100,
    margin_y=100,
    min_matches=10,
    threshold=0.8,
    scales=[0.9, 1.0, 1.1],
):
    img = cv2.imread(screenshot_path, cv2.IMREAD_COLOR)
    template = cv2.imread(template_path, cv2.IMREAD_COLOR)

    if img is None:
        print("Error: Could not load screenshot.")
        return None, None

    if template is None:
        print("Error: Could not load template.")
        return None, None

    if approx_x is not None and approx_y is not None:
        H, W = img.shape[:2]
        x_start = max(0, approx_x - margin_x)
        y_start = max(0, approx_y - margin_y)
        x_end = min(W, approx_x + margin_x)
        y_end = min(H, approx_y + margin_y)
        cropped_img = img[y_start:y_end, x_start:x_end]
        offset_x, offset_y = x_start, y_start
    else:
        cropped_img = img
        offset_x, offset_y = 0, 0

    if cropped_img is None or cropped_img.size == 0:
        print(f"Warning: Crop area for {template_path} is empty or outside image boundaries.")
        return None, None

    scene_gray = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY)

    orb = cv2.ORB_create()
    kp1, des1 = orb.detectAndCompute(template_gray, None)
    kp2, des2 = orb.detectAndCompute(scene_gray, None)

    if des1 is not None and des2 is not None and len(des1) > 0 and len(des2) > 0:
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = bf.match(des1, des2)
        matches = sorted(matches, key=lambda m: m.distance)

        if len(matches) > min_matches:
            # Compute homography
            src_pts = np.float32([kp1[m.queryIdx].pt for m in matches]).reshape(
                -1, 1, 2
            )
            dst_pts = np.float32([kp2[m.trainIdx].pt for m in matches]).reshape(
                -1, 1, 2
            )
            M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)

            if M is not None:
                h_t, w_t = template_gray.shape
                pts = np.float32([[0, 0], [w_t, 0], [w_t, h_t], [0, h_t]]).reshape(
                    -1, 1, 2
                )
                dst_corners = cv2.perspectiveTransform(pts, M)

                center_x_cropped = int(np.mean(dst_corners[:, 0, 0]))
                center_y_cropped = int(np.mean(dst_corners[:, 0, 1]))
                center_x = center_x_cropped + offset_x
                center_y = center_y_cropped + offset_y
                return center_x, center_y

    # Fallback: Multi-Scale Template Matching
    img_gray = cv2.cvtColor(cropped_img, cv2.COLOR_BGR2GRAY)
    w_t, h_t = template_gray.shape[::-1]

    for scale in scales:
        resized_template = cv2.resize(
            template_gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
        )
        if resized_template.shape[0] > img_gray.shape[0] or resized_template.shape[1] > img_gray.shape[1]:
            # Template is larger than image, skip this scale
            continue

        try:
            res = cv2.matchTemplate(img_gray, resized_template, cv2.TM_CCOEFF_NORMED)
        except cv2.error:
            continue

        loc = np.where(res >= threshold)

        if len(loc[0]) != 0:
            top_left = (loc[1][0], loc[0][0])
            tw, th = resized_template.shape[::-1]
            center_x_cropped = top_left[0] + tw // 2
            center_y_cropped = top_left[1] + th // 2
            center_x = center_x_cropped + offset_x
            center_y = center_y_cropped + offset_y
            return center_x, center_y

    # If no match found
    return None, None


def type_text_slow(device, text, per_char_delay=0.1):
    """
    Simulates typing text character by character.
    Slower, but you can see it appear on screen.
    """
    for char in text:
        # Handle space character, since 'input text " "' can be problematic
        # '%s' is recognized as a space by ADB shell.
        if char == " ":
            char = "%s"
        # You may also need to handle special characters or quotes
        device.shell(f"input text {char}")
        time.sleep(per_char_delay)


# Use to connect directly
def connect_device(user_ip_address="127.0.0.1"):
    adb = AdbClient(host=user_ip_address, port=5037)
    devices = adb.devices()

    if len(devices) == 0:
        print("No devices connected")
        return None
    device = devices[0]
    print(f"Connected to {device.serial}")
    return device


# Use to connect remotely from docker container
def connect_device_remote(user_ip_address="127.0.0.1"):
    adb = AdbClient(host="host.docker.internal", port=5037)
    
    # Split port if provided in the string (e.g. 127.0.0.1:5555)
    target_port = 5555
    target_ip = user_ip_address
    if ":" in user_ip_address:
        target_ip, port_str = user_ip_address.split(":")
        target_port = int(port_str)

    print(f"Attempting to connect to {target_ip}:{target_port}...")
    connection_result = adb.remote_connect(target_ip, target_port)
    print("Connection result:", connection_result)
    
    # Give it a second to register
    time.sleep(1)
    devices = adb.devices()

    if len(devices) == 0:
        print("No devices found on ADB server.")
        return None
    
    # Specifically look for the requested device to avoid picking up others (like physical phones)
    target_serial = f"{target_ip}:{target_port}"
    for d in devices:
        if target_serial in d.serial or user_ip_address in d.serial:
            print(f"Successfully connected to target device: {d.serial}")
            return d
            
    # Fallback to first device if we can't find exact match, but warn
    print(f"Warning: Could not find exact match for {target_serial}. Found: {[d.serial for d in devices]}")
    device = devices[0]
    print(f"Using first available device: {device.serial}")
    return device


def capture_screenshot(device, filename):
    result = device.screencap()
    with open("images/" + str(filename) + ".png", "wb") as fp:
        fp.write(result)
    return "images/" + str(filename) + ".png"


def tap(device, x, y):
    device.shell(f"input tap {x} {y}")


def input_text(device, text):
    """Safe text input for ADB using %s for spaces"""
    # The most reliable way for ADB 'input text' is to replace spaces with %s
    # and NOT use quotes around the string in the shell command.
    # We also remove other problematic shell characters for now.
    clean_text = "".join(c for c in text if c.isalnum() or c in " ,.?!'()")
    adb_text = clean_text.replace(" ", "%s")
    
    print(f"⌨️  ADB input: {adb_text[:40]}...")
    device.shell(f"input text {adb_text}")


def swipe(device, x1, y1, x2, y2, duration=800):  # Slightly slower swipe for better emulator response
    device.shell(f"input swipe {x1} {y1} {x2} {y2} {duration}")


def extract_text_from_image(image_path):
    # Load image with OpenCV for preprocessing
    img = cv2.imread(image_path)
    if img is None:
        return ""
        
    # Preprocessing to improve OCR accuracy
    # 1. Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    # 2. Thresholding (Otsu's binarization) to make text pop
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Save processed image for debugging (optional)
    # cv2.imwrite("images/processed_ocr.png", thresh)
    
    # Use Tesseract on the thresholded image
    text = pytesseract.image_to_string(thresh)
    return text.strip()


def do_comparision(profile_image, sample_images):
    """
    Returns an average distance score for the best match among the sample_images.
    A lower score indicates a better match.
    If no matches found, returns a high value (indicating poor match).
    """
    orb = cv2.ORB_create()
    kp1, des1 = orb.detectAndCompute(profile_image, None)
    if des1 is None or len(des1) == 0:
        return float("inf")  # No features in profile image

    best_score = float("inf")
    for sample_image in sample_images:
        kp2, des2 = orb.detectAndCompute(sample_image, None)
        if des2 is None or len(des2) == 0:
            continue
        bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        matches = bf.match(des1, des2)

        if len(matches) == 0:
            continue

        matches = sorted(matches, key=lambda x: x.distance)
        score = sum([match.distance for match in matches]) / len(matches)
        if score < best_score:
            best_score = score

    return best_score if best_score != float("inf") else float("inf")


def generate_comment(profile_text, profile_name="there"):
    system_prompt = """You are a confident, dominant man who knows what he wants. You're direct, mysterious, and effortlessly magnetic. Your messages are flirty but never desperate, forward but never crude. You create intrigue and sexual tension through confidence and curiosity."""

    user_input = f"""
    Create a flirty opening message that demands a response.
    
    Target's Profile: {profile_text}
    Target's Name: {profile_name}
    
    Your voice:
    - FLIRTY: playful confidence, subtle sexual tension
    - DIRECT: no games, say what you mean
    - MYSTERIOUS: hint at depth without revealing everything
    - FORWARD: take charge, lead the conversation
    - MASCULINE: grounded, dominant energy
    - DOMINANT: you're the prize, make them chase
    
    Guidelines:
    1. Focus entirely on their profile content
    2. Notice something intriguing from their profile
    3. Be forward and assume attraction
    4. **CRITICAL: Keep it under 150 characters total**
    5. **MUST end with a COMPELLING OPEN-ENDED QUESTION they can't ignore**
    
    The question should:
    - Make them think
    - Relate to their profile
    - Create curiosity about you
    - Feel slightly challenging/playful
    
    Examples of good questions:
    - "What's the wildest thing you've done for adventure?"
    - "When do you feel most alive?"
    - "What secret are you keeping from your friends?"
    
    Be bold. Be magnetic. Make them want to respond.
    Keep it SHORT - under 150 characters!
    
    IMPORTANT: Do NOT use emojis. They cannot be typed. Use ONLY text.
    
    Return ONLY the message text - no analysis, just the raw message.
    """

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4o-mini",  # Switched to gpt-4o-mini (cheaper & faster)
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input},
            ],
            max_tokens=80,
            temperature=0.8,
        )

        full_response = response.choices[0].message["content"].strip()
        
        # Parse the response to get just the message for the app
        # Handle cases where A. The Message: might be bolded as **A. The Message:**
        import re
        
        # Robust regex-based extraction
        message_match = re.search(r'(?:A\.\s+)?(?:The\s+Message|Message):\s*(.*?)(?=\n[BC]\.|B\.\s+The\s+Breakdown|$)', full_response, re.DOTALL | re.IGNORECASE)
        breakdown_match = re.search(r'(?:B\.\s+)?(?:The\s+Breakdown|Breakdown):\s*(.*)', full_response, re.DOTALL | re.IGNORECASE)
        
        if message_match:
            comment = message_match.group(1).strip()
            
            # Additional cleanup: remove markdown bolding and surrounding quotes
            comment = re.sub(r'\*\*', '', comment)
            comment = comment.strip('"')
            comment = comment.strip("'")
            comment = comment.strip()
            
            if breakdown_match:
                # Print the full analysis to console
                print("\n--- SPARX ANALYSIS ---")
                print(breakdown_match.group(1).strip())
                print("----------------------\n")
        else:
            # Fallback for old tagging format
            message_start = full_response.find("A. The Message:")
            breakdown_start = full_response.find("B. The Breakdown:")
            
            if message_start != -1:
                msg_start_index = message_start + len("A. The Message:")
                if breakdown_start != -1:
                    comment = full_response[msg_start_index:breakdown_start].strip()
                else:
                    comment = full_response[msg_start_index:].strip()
            else:
                print("Warning: Could not parse Sparx format, using raw response.")
                comment = full_response

        # Clean up quotes if present
        if comment.startswith('"') and comment.endswith('"'):
            comment = comment[1:-1]

        return comment

    except Exception as e:
        print(f"Error generating comment: {e}")
        return "Hi, you seem cool!"


def get_screen_resolution(device):
    output = device.shell("wm size")
    print("screen size: ", output)
    resolution = output.strip().split(":")[1].strip()
    width, height = map(int, resolution.split("x"))
    return width, height


def open_hinge(device):
    package_name = "co.match.android.matchhinge"
    device.shell(f"monkey -p {package_name} -c android.intent.category.LAUNCHER 1")
    time.sleep(5)
