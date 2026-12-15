import json
import os
from pathlib import Path

import httpx

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
API_KEY = os.getenv("ADMIN_API_KEY", "demo-admin-key")


def main() -> None:
    dataset = Path(__file__).resolve().parents[1] / "app" / "static" / "samples.json"
    for payload in json.loads(dataset.read_text(encoding="utf-8")):
        response = httpx.post(
            f"{BASE_URL}/v1/documents",
            json=payload,
            headers={"X-API-Key": API_KEY},
            timeout=30,
        )
        if response.status_code == 409:
            print(f"SKIP {payload['title']}: already ingested")
        else:
            response.raise_for_status()
            print(f"INGESTED {payload['title']}: {response.json()['id']}")


if __name__ == "__main__":
    main()
