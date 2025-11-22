import requests
import json

# D-ID API configuration
API_KEY = "YW1hbnNhbmdoaTIwMTNAZ21haWwuY29t:7zr1dMXVcgLXQxa8oaW7h"
BASE_URL = "https://api.d-id.com"

HEADERS = {
    "Authorization": f"Basic {API_KEY}",
    "Content-Type": "application/json"
}

def create_agent():
    """Create a new D-ID Agent."""
    url = f"{BASE_URL}/agents"

    payload = {
        "presenter": {
            "type": "talk",
            "voice": {
                "type": "microsoft",
                "voice_id": "en-US-JennyMultilingualV2Neural"
            },
            "thumbnail": "https://create-images-results.d-id.com/DefaultPresenters/Zivva_f/thumbnail.jpeg",
            "source_url": "https://create-images-results.d-id.com/DefaultPresenters/Zivva_f/thumbnail.jpeg"
        },
        "llm": {
            "type": "openai",
            "provider": "openai",
            "model": "gpt-4o-mini",
            "instructions": "You are a helpful AI assistant designed to provide information and answer questions."
        },
        "preview_name": "MyAgent"
    }

    response = requests.post(url, headers=HEADERS, json=payload)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.json()

if __name__ == "__main__":
    result = create_agent()
