import json
import os

import httpx

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")
API_KEY = os.getenv("ANALYST_API_KEY", "demo-analyst-key")


def main() -> None:
    response = httpx.post(
        f"{BASE_URL}/v1/query",
        json={"question": "What steps are required for a severity-one incident?"},
        headers={"X-API-Key": API_KEY},
        timeout=30,
    )
    response.raise_for_status()
    print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    main()
