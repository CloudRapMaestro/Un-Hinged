# 💘 Un-hinged: The Adaptive Hinge Automation Bot

> **A Dockerized, AI-powered automation tool for Hinge that uses Computer Vision (OCR), Adaptive Gesture Learning, and LLMs (GPT-4o) to intelligently interact with profiles.**

## 🚀 Overview

This application automates the process of interacting with Hinge profiles on an Android emulator (BlueStacks) via ADB. Unlike brittle macro scripts, this bot uses a **self-correcting adaptive system** that learns from its environment.

It doesn't just blindly click; it "sees" the screen using OCR (Tesseract) and "thinks" using OpenAI's GPT models to generate context-aware, flirty opening lines that drive engagement.

## ✨ Key Features

*   **🧠 Adaptive Gesture Learning**: The bot learns exactly where buttons are. If a click fails (e.g., missed the "Like" button), it self-corrects, searches for the button's true position, and proactively updates its internal coordinate database (`gesture_library.json`).
*   **👁️ Computer Vision & OCR**: Uses `Tesseract OCR` and `OpenCV` to read profile bios, prompts, and detect UI state changes (e.g., verifying if the "Comment" overlay appeared).
*   **💬 Context-Aware AI Messaging**: Extracts profile text and prompts using OCR, then feeds this context to **GPT-4o-mini**, which is prompted with a specific "flirty & direct" persona to craft unique, engaging openers.
*   **🐳 Fully Dockerized**: Runs in an isolated container with all dependencies (ADB, Tesseract, Python, OpenCV) pre-installed. No chaotic local environment setup needed.
*   **🛡️ Human-Like Behavior**: Implements random wait times, natural scrolling curves, and double-tap logic to mimic authentic user behavior and avoid bot detection.

---

## 🛠️ Step-by-Step Installation Guide

### Prerequisities
Before you begin, ensure you have these installed:
1.  **[Docker Desktop](https://www.docker.com/products/docker-desktop/)**: Required to run the isolated bot environment.
2.  **[BlueStacks 5](https://www.bluestacks.com/)**: The Android emulator where Hinge will run.
3.  **Hinge App**: Installed and logged in on BlueStacks.

### Step 1: Configure BlueStacks
The bot needs to communicate with BlueStacks via ADB.
1.  Open **BlueStacks Settings**.
2.  Go to the **Advanced** tab.
3.  Enable **Android Debug Bridge (ADB)**.
4.  Note the **ADB Port** (usually `127.0.0.1:5555`).
5.  **Important**: Go to **Display** settings and ensure resolution is **1080x1920 (Portrait)**.

### Step 2: Clone the Repo
Open your terminal (Command Prompt or PowerShell) and run:
```bash
git clone https://github.com/CloudRapMaestro/Un-Hinged.git
cd Un-Hinged
```

### Step 3: Setup Environment Secrets
The bot needs your OpenAI key to generate messages.
1.  Create a new file named `.env` in the root folder.
2.  Add your API key and device IP (copy/paste the block below):

```ini
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxx
DEVICE_IP=host.docker.internal:5555
```
*Note: `host.docker.internal:5555` allows the Docker container to talk to BlueStacks running on your Windows host.*

### Step 4: Build the Docker Image
This installs all dependencies (Python, Tesseract, OCR engines) into a tidy container.
```bash
docker build -t hinge-bot -f ./docker/Dockerfile .
```
*(This may take a few minutes the first time it runs)*

### Step 5: Run the Bot 🚀
Launch the automation!
```bash
docker run --add-host=host.docker.internal:host-gateway hinge-bot
```

---

## 🚦 How It Works (The "Machine Learning" Part)

Once running, the bot performs the following loop:

1.  **👀 SIGHT (OCR)**: It takes a screenshot and uses Computer Vision to read the bio, prompts, and name.
2.  **🧠 THOUGHT (LLM)**: It sends this text to GPT-4o-mini. The AI is instructed to ignore the name (to avoid errors) and craft a cheeky, direct opening line based purely on the profile's vibe.
3.  **👆 ACTION (Adaptive)**:
    *   It attempts to click the "Heart" button.
    *   **Self-Correction**: It immediately takes a screenshot to verify if the "Comment" input opened.
    *   **Failure Recovery**: If it missed, it enters a "Search Pattern," clicking around the area until it hits the button. It then **learns** this new coordinate and saves it to `app/gesture_library.json`.
4.  **⌨️ ENGAGE**: It types the message (checking for safeguards like empty text) and clicks "Send."

---

## 🛠️ Troubleshooting

**"ADB Connection Failed"**
*   Make sure BlueStacks is actually open.
*   Ensure "ADB Enabled" is checked in BlueStacks settings.

**"Bot isn't clicking the right spot"**
*   Delete the `app/gesture_library.json` file to reset its brain.
*   Restart the bot; it will recalibrate from default values.

**"Message says %s"**
*   This is a known legacy issue with ADB text escaping, but it has been patched in the latest version to handle spaces and special chars correctly.

---

## ⚠️ Disclaimer
This software is for **educational and research purposes only**. Using automation tools on dating apps may violate their Terms of Service. Use responsibly and at your own risk.
