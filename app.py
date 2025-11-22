from flask import Flask, render_template, request, jsonify
from openai import OpenAI
from datetime import datetime, timedelta
from dotenv import load_dotenv
import requests
import json
import os

load_dotenv()

app = Flask(__name__)

# OpenAI API configuration
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# D-ID API configuration
DID_API_KEY = os.environ.get("DID_API_KEY")
DID_BASE_URL = "https://api.d-id.com"

# Fish Audio API configuration (for text-to-speech)
FISH_API_KEY = os.environ.get("FISH_API_KEY")
FISH_MODEL_PRO = "bf322df2096a46f18c579d0baa36f41d"
FISH_MODEL_GOOFY = "54e3a85ac9594ffa83264b8a494b901b"

DID_HEADERS = {
    "Authorization": f"Basic {DID_API_KEY}",
    "Content-Type": "application/json"
}

def text_to_speech(text, voice="pro"):
    """Convert text to audio using Fish Audio API."""
    model_id = FISH_MODEL_PRO if voice == "pro" else FISH_MODEL_GOOFY

    response = requests.post(
        "https://api.fish.audio/v1/tts",
        headers={
            "Authorization": f"Bearer {FISH_API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "text": text,
            "reference_id": model_id,
            "format": "mp3",
            "mp3_bitrate": 128
        }
    )

    if response.status_code != 200:
        raise Exception(f"Fish Audio API error: {response.text}")

    return response.content  # Returns MP3 bytes

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Background image path
BACKGROUND_IMAGE = "/Users/amansanghi/Desktop/madhacks/background.jpg"

def upload_image_to_did(image_path):
    """Upload a local image to D-ID and return the URL."""
    url = f"{DID_BASE_URL}/images"
    headers = {"Authorization": f"Basic {DID_API_KEY}"}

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

@app.route("/generate-script", methods=["POST"])
def generate_script():
    """Generate a news script based on location and topics using OpenAI with web search."""
    data = request.get_json()
    location = data.get("location", "")
    topics = data.get("topics", [])

    if not location or not topics:
        return jsonify({"error": "Location and topics are required"}), 400

    topics_str = ", ".join(topics)
    two_weeks_ago = (datetime.now() - timedelta(days=14)).strftime("%B %d, %Y")
    today = datetime.now().strftime("%B %d, %Y")

    try:
        # Use OpenAI with web search to find and generate news script
        response = openai_client.responses.create(
            model="gpt-4o",
            tools=[{"type": "web_search_preview"}],
            input=f"""You are a professional news anchor writing a script for a 1-minute video news broadcast.

Search for the most important and interesting news stories from {two_weeks_ago} to {today} that are relevant to someone in {location} who cares about: {topics_str}.

Then write a flowing, engaging news script that:
- Is exactly 150-170 words (about 1 minute when read aloud)
- Covers 2-3 of the most significant stories you found
- Is written to be read directly by a news anchor
- Has smooth transitions between stories
- Sounds natural and conversational, not robotic
- Does NOT include any headers, bullet points, or formatting
- Does NOT include phrases like "Good evening" or sign-offs
- Starts directly with the news content
- NEVER include citations, sources, links, or references in parentheses
- NEVER include URLs or website names
- Write as pure spoken text with no markdown formatting whatsoever

Write ONLY the script text, nothing else. No sources, no citations, no links."""
        )

        script = response.output_text
        return jsonify({"script": script})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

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
    url = f"{DID_BASE_URL}/audios"
    headers = {"Authorization": f"Basic {DID_API_KEY}"}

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
    clip_url = f"{DID_BASE_URL}/clips"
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
    clip_response = requests.post(clip_url, headers=DID_HEADERS, json=payload)
    print(f"Clip response: {clip_response.status_code} - {clip_response.text}")

    if clip_response.status_code != 201:
        return jsonify({"error": "Failed to create clip", "details": clip_response.json()}), 500

    clip_data = clip_response.json()
    return jsonify({"clip_id": clip_data["id"], "status": clip_data["status"]})

@app.route("/generate", methods=["POST"])
def generate_from_text():
    """Generate avatar video from text input."""
    data = request.get_json()
    text = data.get("text", "")
    voice = data.get("voice", "pro")  # "pro" or "goofy"

    if not text:
        return jsonify({"error": "No text provided"}), 400

    try:
        # Convert text to audio using Fish Audio
        print(f"Converting text to audio: {text[:50]}...")
        audio_bytes = text_to_speech(text, voice)

        # Save audio locally
        filepath = os.path.join(UPLOAD_FOLDER, "tts_audio.mp3")
        with open(filepath, "wb") as f:
            f.write(audio_bytes)

        # Upload audio to D-ID
        url = f"{DID_BASE_URL}/audios"
        headers = {"Authorization": f"Basic {DID_API_KEY}"}

        with open(filepath, "rb") as f:
            files = {"audio": ("audio.mp3", f, "audio/mpeg")}
            response = requests.post(url, headers=headers, files=files)

        if response.status_code != 201:
            return jsonify({"error": "Failed to upload audio", "details": response.json()}), 500

        audio_url = response.json()["url"]

        # Create clip with presenter based on voice choice
        clip_url = f"{DID_BASE_URL}/clips"

        if voice == "goofy":
            # Goofy mode: use Joseph presenter with default background
            payload = {
                "script": {
                    "type": "audio",
                    "audio_url": audio_url
                },
                "presenter_id": "v2_public_Joseph_NoHands_OrangeShirt_Lab@hfdqirrsX9"
            }
        else:
            # Professional mode: use Darren presenter with custom background
            background_url = upload_image_to_did(BACKGROUND_IMAGE)
            payload = {
                "script": {
                    "type": "audio",
                    "audio_url": audio_url
                },
                "presenter_id": "v2_public_darren@JgxEH6fBQJ"
            }
            if background_url:
                payload["background"] = {"source_url": background_url}

        clip_response = requests.post(clip_url, headers=DID_HEADERS, json=payload)

        if clip_response.status_code != 201:
            return jsonify({"error": "Failed to create clip", "details": clip_response.json()}), 500

        clip_data = clip_response.json()
        return jsonify({"clip_id": clip_data["id"], "status": clip_data["status"]})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/status/<clip_id>")
def check_status(clip_id):
    url = f"{DID_BASE_URL}/clips/{clip_id}"
    response = requests.get(url, headers=DID_HEADERS)
    data = response.json()

    result = {
        "status": data.get("status"),
        "result_url": data.get("result_url")
    }
    return jsonify(result)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
