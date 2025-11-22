import requests
import json

# D-ID API configuration
API_KEY = "YW1hbnNhbmdoaTIwMTNAZ21haWwuY29t:7zr1dMXVcgLXQxa8oaW7h"
BASE_URL = "https://api.d-id.com"

HEADERS = {
    "Authorization": f"Basic {API_KEY}",
    "Content-Type": "application/json"
}

def upload_audio(file_path):
    """Upload a local audio file to D-ID."""
    url = f"{BASE_URL}/audios"

    headers = {
        "Authorization": f"Basic {API_KEY}",
    }

    with open(file_path, "rb") as f:
        files = {"audio": (file_path.split("/")[-1], f, "audio/mpeg")}
        response = requests.post(url, headers=headers, files=files)

    print(f"Upload Status: {response.status_code}")
    print(f"Upload Response: {json.dumps(response.json(), indent=2)}")
    return response.json()

def create_clip(audio_url, presenter_id="amy-Aq6OmGZnMt"):
    """Create a clip from an audio file."""
    url = f"{BASE_URL}/clips"

    payload = {
        "script": {
            "type": "audio",
            "audio_url": audio_url
        },
        "presenter_id": presenter_id
    }

    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.json()

def get_clip_status(clip_id):
    """Check the status of a clip."""
    url = f"{BASE_URL}/clips/{clip_id}"
    response = requests.get(url, headers=HEADERS)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.json()

if __name__ == "__main__":
    # Upload local audio file
    audio_file = "/Users/amansanghi/Desktop/madhacks/newscast.mp3"
    upload_result = upload_audio(audio_file)

    # Get the URL from upload response and create clip
    if "url" in upload_result:
        audio_url = upload_result["url"]
        create_clip(audio_url)
