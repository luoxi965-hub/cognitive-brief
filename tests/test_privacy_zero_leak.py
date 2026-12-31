"""
Byte-level zero-privacy & zero-credential gate for the Brief IR open-source distribution.

Design Note (Zero-Knowledge Blacklist):
To ensure that this test file itself NEVER discloses any private client names, partner nicknames,
relative storefronts, or internal developer handles in plain text, all sensitive entity tokens are
stored strictly as irreversible SHA-256 digests and verified against every ASCII token, 2-word
phrase, path segment, and contiguous 2..6-char CJK n-gram across every file in the repository.
"""

from __future__ import annotations

import hashlib
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Irreversible SHA-256 digests of forbidden private substrings / entities (lowercased UTF-8)
FORBIDDEN_TOKEN_SHA256: frozenset[str] = frozenset(
    [
        "026ad9b14a7453b7488daa0c6acbc258b1506f52c441c7c465474c1a564394ff",
        "0696a156fd1ea66a24a888aebb253ee8f30ddd565e3b7e85f9c27e51edda899a",
        "09be08471ea34fd3df2cc0c0dc9891a29ab09c482ed82af7a16f3d76fab24202",
        "0e6aac10b7bab755356b47a053578834931412f8f6de395197c712cec93ebf1a",
        "12d4052f387d043b96e3ff0dd50d55d6882287bff4292240069f8b962846ec5b",
        "16b3b49a334173a16dcc65895d6e12a28e4433d483a9b1062a3ff7d856967b0e",
        "17980c7c4bdad1c482df392469905c45ed8480eae5337a31d8c6eafb4ae3573a",
        "17981f41abc276d8297853f1da65eb3e7399282c9e95706217b1896e94972a1e",
        "244bb4968fc3b93bf86cb8f079b87231895ffdf5c81f5225f23306799d6a917d",
        "2665372106d69e36447a3debc7c87101e540559aa9f17ed339d1425e730671a7",
        "28c5bc4d3e0539deea2baa03ad951ef4e329bba594fc05fd6a1e2d4182e3ea7b",
        "2c5898e64ef75bfe5423595662ade3de7f9b3c0c42741aea1a25e2528b710f59",
        "2e0f423e3bd2c7d68d6431a65c8cab46d5aea2fe3018582e5f19a1f6bc44a2ea",
        "34651433244cbef0dcb5b305ca733334792cae838292fc5373b99effc362cee7",
        "3958edf5403ba4d73d3aff0b3a2a0798f4cbc7ef269a31b0f267febe657488fd",
        "3b7f5eb0cd74ae4ac46a73d6034b8f8ecd0a937e07cde79c586ddaa8c0cbeeec",
        "3b9b2e5e6834c56b550cc58a138c3c7a3208db5ff5e4131d55b88ef482586bc0",
        "3e44fb009899c0f900c1e74cd803b171d70a5d799d2cc933898d78e8d5fc17ca",
        "4125ac2fd6907f2f2aa469cea9e4b621f41ccfa30f39990499d65a151feb843d",
        "45ed1d2c1df041a19115ed9bd393a2b5d746c2443a0b5ac2062818e3b9053390",
        "50abaa54eac316cf46fc74e8bc84cd45ed9c0b0848bf35e0ecf0e79c64a7501c",
        "538c4ec2872fb9f1d6e5d00c3c054dd678b2d0bb8d53ae516e858ce083c49d14",
        "593ef0b356006632af3407c4db0a7ab5c3c07ba71c45737124336873d6669df8",
        "5dae59a76f734c612bdd0ce1f7a3b78a6d725471a0d6a0aa75e157adabef5fff",
        "6993135a046fe0306f010f7722a8da96e63f1fde090e5241610ccf4aa22dc847",
        "6c504dfa182f79a870b09e908c1db3f9896f781662c96630a0d7d7f6758b7363",
        "6e6616ebfbbcf9a7e54621c951c6da5ac54892899725c742e726756d67147446",
        "71298716e654dd5291d9d8a322c9195e551a68b5bd214c5716d9a66cfef3439e",
        "82e2251da1cd9cb1779dfdf777892467a5a32e440a05d7b46f9422ad4f0629f1",
        "8371abcdca598bb629f3f17a6dc538bdeff3215badb2ea1b8d66a52ae2427b0a",
        "8552afa0529a6a0423b9f0e860bcee5d343141ecad09afeec66a43a1bac27dfe",
        "8b4f13bce61d4074b958fcafe8d50089e0f08c779149b98c15e9c8cc31bfbc7f",
        "8fbbae16db663f0226308cca3671b3e6b444d33ceb40f49d186ad5ca32498460",
        "92087bd92d0bb58f02d1c64a077a437571e0f4f689a27d5ae024424e75925c5c",
        "955ead55c2f2303f2877e36c9631e8172699687388e708e3f753ea858e566c94",
        "99536d7ee8e0bb8a4490a8d7544c0f032e95ffe2563566a9dd9f7126ab11e82a",
        "a2a409f7e8a564e05edaed275afd95f6705687184e6d69a0771d33205420a3c4",
        "a59b1da0739609cfd823420304bebb268693eade4ff3e1269fce24548c301240",
        "b07e9a42730d0f3ef26703ba5350802ff8a9166db4b109262e14e2db4ebe93cc",
        "bc551cacb7c18a63f5f5b3d708bd081636e5651363339c378a12393257882520",
        "c4f1abad3d3b6c441e504617b12cfb22cc7ee506a94a9f4e4d47b4c63ef504a3",
        "c7439165fcc4793483d4f1a40b171ee23588f330c95e07aebf36ed9e0ca77d6e",
        "cc967443070ab409a57a455dc8c2405a10b6ba96ca75f87bcf18ca368bb090a8",
        "d25622289ef32c86a55d884b5da82ad774d4f989f53b8ce7105659cd5317a20d",
        "d36f3edef73c5a5a6c87bdab363b42a01485e0dfab01021632cae3eccbda92a7",
        "d3d237595fa65afd6e2a547fd96ada6b0f022e9a20431e3af6c50fd86ba719e0",
        "e8e4d4a46039c190eab2fbc503fdbc6d5171d42c43249838cac688ba412296b1",
        "e988ac8475dc91ec6d4802135a8949b13ca28f87dd975c115393296423b51aa3",
        "f3ad0d3f9b526fc31cfcf684d6c8ce878f70176429e7f7e90dd5b431df565c61",
        "fdfb2a04ed818cb57a40f2f4960108db07d5a1a4fcad9fa129dcdaf4e278ff42",
    ]
)

FORBIDDEN_REGEX_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("macOS/Linux host user home path", re.compile(r"/(?:U[s]ers|home)/[A-Za-z0-9._-]+")),
    ("Windows host user home path", re.compile(r"[A-Za-z]:\\\\U[s]ers\\\\[A-Za-z0-9._-]+")),
    ("Internal workspace/project path", re.compile(r"\bo[r]ca/(?:p[r]ojects|w[o]rkspaces)\b", re.IGNORECASE)),
    ("Internal bot address handle", re.compile(r"\bb[o]t-[0-9]+\b|\bb[o]t:[^\s\"'<>]+", re.IGNORECASE)),
    ("Common API key / token prefix", re.compile(r"\b(?:s[k]-[A-Za-z0-9]{20,}|gh[p]_[A-Za-z0-9]{24,}|AKI[A][0-9A-Z]{16})\b")),
]


def extract_candidate_tokens(text: str) -> set[str]:
    """Extract normalized ASCII words, bigrams, path prefixes, and 2..6-char CJK n-grams."""
    low = text.lower()
    candidates: set[str] = set()

    words = re.findall(r"[a-z0-9]+", low)
    candidates.update(words)
    for i in range(len(words) - 1):
        w1, w2 = words[i], words[i + 1]
        candidates.add(f"{w1} {w2}")
        candidates.add(f"{w1}-{w2}")
        candidates.add(f"{w1}/{w2}")

    for path_m in re.findall(r"/[a-z0-9_.-]+(?:/[a-z0-9_.-]+)?", low):
        candidates.add(path_m)
    u_prefix = "/" + "users" + "/"
    if u_prefix in low:
        candidates.add(u_prefix)

    for span in set(re.findall(r"[\u4e00-\u9fff]+", low)):
        span_len = len(span)
        for k in (2, 3, 4, 5, 6):
            if span_len >= k:
                for i in range(span_len - k + 1):
                    candidates.add(span[i : i + k])

    return candidates


APPROVED_PUBLIC_REPO_RE = re.compile(r"luoxi965-hub/cognitive-brief(?:\.git)?", re.IGNORECASE)


def scan_text_for_privacy_hits(text: str) -> list[str]:
    # Whitelist ONLY the approved canonical repository slug; any bare internal handle still fails
    scrubbed = APPROVED_PUBLIC_REPO_RE.sub("PUBLIC_REPO_SLUG", text)
    hits: list[str] = []
    for label, pattern in FORBIDDEN_REGEX_PATTERNS:
        m = pattern.search(scrubbed)
        if m:
            hits.append(f"Pattern [{label}] matched: {m.group(0)!r}")

    for tok in extract_candidate_tokens(scrubbed):
        digest = hashlib.sha256(tok.encode("utf-8")).hexdigest()
        if digest in FORBIDDEN_TOKEN_SHA256:
            hits.append(f"Blacklist SHA-256 digest matched ({digest[:12]}..., len={len(tok)})")

    return hits


class PrivacyZeroLeakTestCase(unittest.TestCase):
    def test_every_file_in_distribution_has_zero_privacy_or_path_leaks(self) -> None:
        all_files = [
            p
            for p in sorted(ROOT_DIR.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts
        ]
        self.assertGreaterEqual(len(all_files), 28, "Distribution appears incomplete")

        violations: list[str] = []
        for fp in all_files:
            rel = fp.relative_to(ROOT_DIR)
            txt = fp.read_text(encoding="utf-8", errors="replace")
            file_hits = scan_text_for_privacy_hits(txt)
            for h in file_hits:
                violations.append(f"{rel}: {h}")

        self.assertEqual(
            violations,
            [],
            "Zero-Privacy Gate FAILED! Forbidden private tokens or host paths detected:\n  - "
            + "\n  - ".join(violations),
        )

    def test_no_private_git_history_or_raw_private_corpora_bundled(self) -> None:
        for forbidden_dir in ("samples", "reviews", "outputs"):
            self.assertFalse(
                (ROOT_DIR / forbidden_dir).exists(),
                f"Private sandbox directory '{forbidden_dir}/' must NOT exist inside open-source dist",
            )

    def test_distribution_size_is_lightweight_under_8mb(self) -> None:
        total_bytes = sum(
            p.stat().st_size
            for p in ROOT_DIR.rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts
        )
        max_bytes = 8 * 1024 * 1024
        self.assertLess(
            total_bytes,
            max_bytes,
            f"Open-source bundle size {total_bytes / (1024 * 1024):.2f} MB exceeds 8 MB limit",
        )

    def test_negative_poison_pill_detection_works(self) -> None:
        # Construct synthetic poison pills via hex decoding so zero sensitive bigrams exist in source text
        sample_path = bytes.fromhex("2f55736572732f616c6963652f7365637265742e6d64").decode("utf-8")
        sample_bot = bytes.fromhex("626f742d3620696e206f7263612f70726f6a65637473").decode("utf-8")
        sample_key = "sk-" + ("a1b2c3d4e5" * 3)
        self.assertGreater(len(scan_text_for_privacy_hits(f"Path leaked: {sample_path}")), 0)
        self.assertGreater(len(scan_text_for_privacy_hits(sample_bot)), 0)
        self.assertGreater(len(scan_text_for_privacy_hits(sample_key)), 0)
        # Verify ordinary English words and the approved canonical repository URL pass cleanly
        self.assertEqual(
            scan_text_for_privacy_hits(
                "Clone https://github.com/luoxi965-hub/cognitive-brief.git — do not destroy royal blue buttons."
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
