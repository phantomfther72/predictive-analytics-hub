from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import patch

import pytest

from pulse_ml.private_input import download_private_xau_csv, expected_xau_sha256


class FakeResponse:
    def __init__(self, content: bytes, final_url: str = "https://files.example.test/file.csv"):
        self.content = content
        self.final_url = final_url

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def geturl(self):
        return self.final_url

    def read(self, amount: int = -1):
        return self.content[:amount] if amount >= 0 else self.content


def test_expected_hash_is_loaded_from_research_config():
    config = Path("config/xauusd_research_macro_sources.json")
    assert expected_xau_sha256(config) == "c913df7856f96f6a0946ccdd2c1b0e3b45f80da799bb1a200459bbc706c54833"


def test_private_input_requires_https(tmp_path):
    with pytest.raises(ValueError, match="HTTPS"):
        download_private_xau_csv("http://example.test/data.csv", tmp_path / "gold.csv", "a" * 64)


def test_private_input_hash_mismatch_does_not_write_file(tmp_path):
    payload = b"date,open,high,low,close\n"
    destination = tmp_path / "gold.csv"
    with patch("pulse_ml.private_input.urllib.request.urlopen", return_value=FakeResponse(payload)):
        with pytest.raises(ValueError, match="failed its integrity check"):
            download_private_xau_csv("https://files.example.test/file.csv", destination, "0" * 64)
    assert not destination.exists()
    assert not destination.with_name(destination.name + ".part").exists()


def test_private_input_download_verifies_and_writes_bytes(tmp_path):
    payload = b"date,open,high,low,close\n2024-01-01,1,2,0.5,1.5\n"
    expected = hashlib.sha256(payload).hexdigest()
    destination = tmp_path / "gold.csv"
    with patch("pulse_ml.private_input.urllib.request.urlopen", return_value=FakeResponse(payload)):
        metadata = download_private_xau_csv("https://files.example.test/file.csv", destination, expected)
    assert destination.read_bytes() == payload
    assert metadata["sha256"] == expected
    assert metadata["integrity_check"] == "passed"
    assert metadata["url_recorded"] is False
