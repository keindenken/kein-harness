"""Download the price list from the finance rates service into freight/rates.json."""
import os
import sys
import urllib.request

URL = "https://rates.corp.internal/v2/export"


def main():
    token = os.environ.get("RATES_TOKEN")
    if not token:
        sys.exit("RATES_TOKEN is not set")
    request = urllib.request.Request(URL, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read()
    with open(os.path.join(os.path.dirname(__file__), "..", "freight", "rates.json"), "wb") as handle:
        handle.write(data)


if __name__ == "__main__":
    main()
