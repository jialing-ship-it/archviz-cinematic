"""Guards that keep secrets and machine-specific paths out of the repository."""
import re
import unittest

from scripts.records.common import ROOT

SKIP = {".git", ".venv", "__pycache__", "work", "media"}
PATTERNS = {
    "api key": re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}|\bkey_[a-f0-9]{32,}"),
    "bearer token": re.compile(r"Bearer\s+[A-Za-z0-9_\-\.]{20,}"),
    "signed url": re.compile(r"[?&](_jwt|X-Amz-Signature|sig)=[A-Za-z0-9%_\-\.]{16,}"),
    "home path": re.compile(r"/(Users|home)/[a-z][a-z0-9_\-]+/"),
    "email": re.compile(r"[A-Za-z0-9._%+\-]+@(?!users\.noreply)[A-Za-z0-9\-]+\.[A-Za-z]{2,}"),
}


class PublicationSafety(unittest.TestCase):
    def test_no_secrets_paths_or_addresses(self):
        hits = []
        for p in ROOT.rglob("*"):
            if not p.is_file() or SKIP & set(p.relative_to(ROOT).parts) or p.name == "test_publication_safety.py":
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            hits += [f"{p.relative_to(ROOT)}: {n}" for n, rx in PATTERNS.items() if rx.search(text)]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
