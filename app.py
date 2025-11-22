from flask import Flask, render_template, request, jsonify
import requests
import json
import time
import os

app = Flask(__name__)

# D-ID API configuration
API_KEY = "YW1hbnNhbmdoaUBzeW5hdGVjaHNvbHV0aW9ucy5jb20:YlzxGheWVKeFCFJzbcoAM"
BASE_URL = "https://api.d-id.com"

HEADERS = {
    "Authorization": f"Basic {API_KEY}",
    "Content-Type": "application/json"
}

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Background image path
BACKGROUND_IMAGE = "/Users/amansanghi/Desktop/madhacks/background.jpg"

def upload_image_to_did(image_path):
    """Upload a local image to D-ID and return the URL."""
    url = f"{BASE_URL}/images"
    headers = {"Authorization": f"Basic {API_KEY}"}

    with open(image_path, "rb") as f:
        content_type = "image/webp" if image_path.endswith(".webp") else "image/jpeg"
        files = {"image": (os.path.basename(image_path), f, content_type)}
        response = requests.post(url, headers=headers, files=files)

    print(f"Image upload status: {response.status_code}")
    print(f"Image upload response: {response.text}")

    if response.status_code == 201:
        return response.json().get("url")
    return None

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/upload", methods=["POST"])
def upload_audio():
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400

    audio_file = request.files["audio"]
    if audio_file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    # Save file locally
    filepath = os.path.join(UPLOAD_FOLDER, "audio.mp3")
    audio_file.save(filepath)

    # Upload to D-ID
    url = f"{BASE_URL}/audios"
    headers = {"Authorization": f"Basic {API_KEY}"}

    with open(filepath, "rb") as f:
        files = {"audio": ("audio.mp3", f, "audio/mpeg")}
        response = requests.post(url, headers=headers, files=files)

    if response.status_code != 201:
        return jsonify({"error": "Failed to upload audio", "details": response.json()}), 500

    audio_data = response.json()
    audio_url = audio_data["url"]

    # Upload background image to D-ID
    background_url = upload_image_to_did(BACKGROUND_IMAGE)
    print(f"Background URL: {background_url}")

    # Create clip with news studio background
    clip_url = f"{BASE_URL}/clips"
    payload = {
        "script": {
            "type": "audio",
            "audio_url": audio_url
        },
        "presenter_id": "v2_public_darren@JgxEH6fBQJ"
    }

    # Only add background if upload succeeded
    if background_url:
        payload["background"] = {"source_url": background_url}

    print(f"Clip payload: {json.dumps(payload, indent=2)}")
    clip_response = requests.post(clip_url, headers=HEADERS, json=payload)
    print(f"Clip response: {clip_response.status_code} - {clip_response.text}")

    if clip_response.status_code != 201:
        return jsonify({"error": "Failed to create clip", "details": clip_response.json()}), 500

    clip_data = clip_response.json()
    return jsonify({"clip_id": clip_data["id"], "status": clip_data["status"]})

@app.route("/status/<clip_id>")
def check_status(clip_id):
    url = f"{BASE_URL}/clips/{clip_id}"
    response = requests.get(url, headers=HEADERS)
    data = response.json()

    result = {
        "status": data.get("status"),
        "result_url": data.get("result_url")
    }
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
