"""Secure retrieval and integrity checks for the private XAU/USD source CSV."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_XAU_DOWNLOAD_BYTES = 10 * 1024 * 1024


def expected_xau_sha256(config_path: str | Path) -> str:
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    expected = str(config.get("target_dataset", {}).get("raw_gold_sha256", "")).lower()
    if len(expected) != 64 or any(char not in "0123456789abcdef" for char in expected):
        raise ValueError("Research config does not contain a valid target_dataset.raw_gold_sha256")
    return expected


def _validate_download_url(download_url: str) -> None:
    parsed = urllib.parse.urlsplit(download_url)
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValueError("XAUUSD_DATA_URL must be a complete HTTPS download URL")
    if parsed.username or parsed.password:
        raise ValueError("Do not embed credentials in XAUUSD_DATA_URL; use a secret-backed download link")


def download_private_xau_csv(
    download_url: str,
    output_path: str | Path,
    expected_sha256: str,
    *,
    timeout: int = 45,
    max_bytes: int = MAX_XAU_DOWNLOAD_BYTES,
) -> dict[str, Any]:
    """Download a private source file without recording or printing its URL."""
    if not download_url:
        raise ValueError(
            "Missing XAUUSD_DATA_URL. Add a repository Actions secret containing "
            "a private HTTPS direct-download URL; see docs/XAUUSD_MACRO_WORKFLOW.md."
        )
    _validate_download_url(download_url)
    expected = expected_sha256.lower()
    if len(expected) != 64 or any(char not in "0123456789abcdef" for char in expected):
        raise ValueError("Expected XAU/USD SHA-256 is not a valid 64-character hexadecimal digest")

    request = urllib.request.Request(
        download_url,
        headers={"User-Agent": "PredictivePulse-Research/0.2 (private dataset retrieval)"},
    )
    content: bytes | None = None
    last_failure: str | None = None
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                final_url = urllib.parse.urlsplit(response.geturl())
                if final_url.scheme.lower() != "https":
                    raise RuntimeError("The private XAU/USD download redirected away from HTTPS")
                content = response.read(max_bytes + 1)
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 429 and exc.code < 500:
                last_failure = f"HTTP {exc.code}"
                break
            last_failure = f"HTTP {exc.code}"
        except (urllib.error.URLError, TimeoutError, OSError):
            last_failure = "network error"
        if attempt < 3:
            time.sleep(2 ** attempt)

    if content is None:
        raise RuntimeError(
            "Private XAU/USD download failed after three attempts. Check the "
            "XAUUSD_DATA_URL secret, link permissions and provider availability. "
            f"Last error category: {last_failure or 'unknown'}."
        ) from None
    if not content:
        raise ValueError("Private XAU/USD download returned an empty file")
    if len(content) > max_bytes:
        raise ValueError(f"Private XAU/USD file exceeds the {max_bytes}-byte safety limit")

    actual = hashlib.sha256(content).hexdigest()
    if actual != expected:
        raise ValueError(
            "Private XAU/USD file failed its integrity check: "
            f"expected SHA-256 {expected}, received {actual}. No file was written."
        )

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    temporary.write_bytes(content)
    temporary.replace(destination)

    return {
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_reference": "GitHub Actions secret XAUUSD_DATA_URL (value redacted)",
        "file_name": destination.name,
        "bytes": len(content),
        "sha256": actual,
        "integrity_check": "passed",
        "url_recorded": False,
    }
