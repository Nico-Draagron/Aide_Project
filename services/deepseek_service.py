import os
import requests

class DeepSeekService:
    def __init__(self):
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        self.base_url = "https://api.deepseek.com/v1"  # ajuste conforme docs

    def query(self, prompt):
        headers = {"Authorization": f"Bearer {self.api_key}"}
        data = {"prompt": prompt}
        response = requests.post(f"{self.base_url}/chat/completions", json=data, headers=headers)
        response.raise_for_status()
        return response.json()