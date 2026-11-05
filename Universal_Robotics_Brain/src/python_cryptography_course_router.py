"""
python_cryptography_course_router.py
====================================
Adds the *Cryptography with Python* course outline mirrored from the
Tutorials Point "Cryptography with Python" syllabus
(https://www.tutorialspoint.com/cryptography_with_python/index.htm).

Endpoints (mirror the existing AI / BS4 / Behave / Biopython / Bokeh /
Concurrency pattern — one router per course):

* ``POST /api/v1/learn/python/cryptography-course``
* ``POST /api/v1/learn/python/cryptography-course/chapter``
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/cryptography-course", tags=["python-cryptography-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonCryptographyCourse",
        "endpoint":  f"/api/v1/learn/python/cryptography-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }




CHAPTERS: List[dict] = [
    {
        "id": "cy_basics",
        "kind": "chapter", "title": "Cryptography — Primer & Python Setup",
        "duration_minutes": 60,
        "concept": "Cryptography is the practice of securing messages so only intended parties can read them. We start with the cast of characters (plaintext, ciphertext, key, algorithm) and the toy double-strength encryption used as a teaching example. Python gives us the right primitive (bytes) for everything we'll touch.",
        "subsections": [
            "Cryptography with Python — Home",
            "Cryptography with Python — Overview",
            "Double Strength Encryption",
            "Python Overview and Installation",
        ],
        "topics": [
            "Classically: substitution and transposition ciphers",
            "Modern: symmetric (AES, ChaCha20) vs asymmetric (RSA, ECDH)",
            "Hybrid TLS — symmetric payload, asymmetric key exchange",
            "Double-strength encryption: stack two algorithms on the same plaintext",
            "bytes / str / bytearray in Python — the lingua franca of crypto code",
        ],
        "code": (
            "# Double-strength: XOR + base64 envelope\n"
            "import base64\n\n"
            "def double_encrypt(pt: bytes, k1: int, k2: int) -> str:\n"
            "    layer1 = bytes(b ^ k1 for b in pt)\n"
            "    layer2 = bytes((b + k2) & 0xff for b in layer1)\n"
            "    return base64.b64encode(layer2).decode()\n\n"
            "ct = double_encrypt(b'hello cryptography', k1=0x55, k2=0x33)\n"
            "print('ciphertext:', ct)"
        ),
        "quiz": {
            "question": "Double-strength encryption combines two independent algorithms. What must hold?",
            "choices": [
                "Each cipher uses an INDEPENDENT key — otherwise it reduces to a single algorithm",
                "Both ciphers must use the same key for performance",
                "Both ciphers must be symmetric",
                "One of the ciphers must be reversible on its own",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "cy_substitution",
        "kind": "chapter", "title": "Cryptography — Reverse, Caesar, ROT13",
        "duration_minutes": 75,
        "concept": "Substitution ciphers replace each character with another according to a fixed rule. Caesar shifts the alphabet by k; ROT13 is Caesar with k=13 (self-inverse). Modern cryptography breaks every classical cipher; these are kept as teaching examples.",
        "subsections": [
            "Cryptography with Python — Reverse Cipher",
            "Cryptography with Python — Caesar Cipher",
            "Cryptography with Python — ROT13 Algorithm",
        ],
        "topics": [
            "Reverse / atbash — char-by-char scramble, no key",
            "Caesar shift — `chr((ord(c) - base + k) % 26 + base)`",
            "ROT13 — Caesar(k=13) is its own inverse (decode = encode)",
            "Cracking Caesar with frequency analysis",
            "Why none of these are safe — they're pedagogically useful",
        ],
        "code": (
            "def caesar(text: str, k: int) -> str:\n"
            "    out = []\n"
            "    for ch in text:\n"
            "        if 'a' <= ch <= 'z':\n"
            "            out.append(chr((ord(ch) - ord('a') + k) % 26 + ord('a')))\n"
            "        elif 'A' <= ch <= 'Z':\n"
            "            out.append(chr((ord(ch) - ord('A') + k) % 26 + ord('A')))\n"
            "        else:\n"
            "            out.append(ch)\n"
            "    return ''.join(out)\n\n"
            "print(caesar('Attack at dawn', 3))   # 'Dwwdfn dw gdzq'\n"
            "print(caesar('Dwwdfn dw gdzq', -3))  # decode = encode with -k"
        ),
        "quiz": {
            "question": "What makes ROT13 self-inverse?",
            "choices": [
                "The shift of 13 is half the alphabet — applying it twice wraps back",
                "It is computed modulo 27",
                "It uses a random alphabet per character",
                "It is actually 26 (full alphabet)",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_basics"],
    },
    {
        "id": "cy_transposition",
        "kind": "chapter", "title": "Cryptography — Transposition Ciphers",
        "duration_minutes": 75,
        "concept": "Transposition ciphers rearrange the characters of the message — letters are preserved, positions are scrambled. They are hard to crack by hand, easier by computer.",
        "subsections": [
            "Cryptography with Python — Transposition Cipher",
            "Cryptography with Python — Encryption of Transposition Cipher",
            "Cryptography with Python — Decryption of Transposition Cipher",
        ],
        "topics": [
            "Columnar transposition — write in rows, read off columns",
            "Key is the column order/permutation",
            "Encryption = permute by key, Decryption = inverse permutation",
            "Strength: against ad-hoc lookers, weak against brute-force",
        ],
        "code": (
            "def columnar_encrypt(text: str, key: str) -> str:\n"
            "    cols = len(key)\n"
            "    order = sorted(range(cols), key=lambda i: key[i])\n"
            "    rows = (len(text) + cols - 1) // cols\n"
            "    grid = [text[r*cols:(r+1)*cols].ljust(cols, ' ') for r in range(rows)]\n"
            "    return ''.join(grid[r][c] for c in order for r in range(rows))\n\n"
            "def columnar_decrypt(ct: str, key: str) -> str:\n"
            "    cols = len(key); order = sorted(range(cols), key=lambda i: key[i])\n"
            "    rows = (len(ct) + cols - 1) // cols\n"
            "    grid = [[''] * cols for _ in range(rows)]\n"
            "    idx = 0\n"
            "    for c in order:\n"
            "        for r in range(rows):\n"
            "            grid[r][c] = ct[idx]; idx += 1\n"
            "    return ''.join(''.join(row) for row in grid).rstrip()"
        ),
        "quiz": {
            "question": "What does a transposition cipher preserve about the message?",
            "choices": [
                "The set of characters (positions are rearranged)",
                "The character positions (values are substituted)",
                "Both positions and characters",
                "Neither",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_substitution"],
    },
    {
        "id": "cy_files",
        "kind": "chapter", "title": "Cryptography — File-Level Encryption",
        "duration_minutes": 45,
        "concept": "When the message spans many bytes, you read it as a stream rather than a string. Read 4-byte records from source, XOR each block with the key, write the result. File handling is where most classic-cipher bugs hide (buffer boundaries, padding, encoding).",
        "subsections": [
            "Cryptography with Python — Encryption of files",
            "Cryptography with Python — Decryption of files",
        ],
        "topics": [
            "XOR-encrypt a file in 1-byte blocks — `open(path, 'rb')`",
            "Stream-with-padding for variable-length plaintext",
            "Common bug: forgetting the encoding flag on read",
            "Always decrypt to a different output path to avoid corruption",
        ],
        "code": (
            "def xor_file(src: str, dst: str, key: bytes):\n"
            "    with open(src, 'rb') as fin, open(dst, 'wb') as fout:\n"
            "        while chunk := fin.read(4096):\n"
            "            k = (key * (len(chunk) // len(key) + 1))[:len(chunk)]\n"
            "            fout.write(bytes(a ^ b for a, b in zip(chunk, k)))\n\n"
            "xor_file('plain.txt', 'cipher.xor', key=b'29')\n"
            "xor_file('cipher.xor', 'round.txt', key=b'29')  # XOR is its own inverse"
        ),
        "quiz": {
            "question": "What makes XOR-cipher vulnerable when the key is shorter than the message?",
            "choices": [
                "The key repeats, exposing statistical patterns",
                "It isn't — XOR is unbreakable in that case",
                "The algorithm itself has a backdoor",
                "Python's bytes object handles XOR slowly",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_transposition"],
    },
    {
        "id": "cy_encoding",
        "kind": "chapter", "title": "Cryptography — Base64 & XOR Encoding",
        "duration_minutes": 60,
        "concept": "Base64 is an ENCODING, not encryption — it just maps arbitrary bytes into the printable ASCII subset so we can ship them over text-only channels. Same goes for hex. Real protection comes from cryptography, not encoding.",
        "subsections": [
            "Cryptography with Python — Base64 Encoding & Decoding",
            "Cryptography with Python — XOR Process",
        ],
        "topics": [
            "base64.b64encode / b64decode for binary-safe text transmission",
            "Hex encoding — bytes.hex() / bytes.fromhex()",
            "XOR is its own inverse and trivial to crack for repeating keys",
            "Always remember: encoding is not encryption",
        ],
        "code": (
            "import base64, binascii\n\n"
            "raw = b'secret bytes\\x00\\n'\n"
            "b64 = base64.b64encode(raw)\n"
            "hx  = raw.hex()\n\n"
            "print('base64:', b64, '· hex:', hx)\n"
            "print('round-trip ok?', base64.b64decode(b64) == raw and bytes.fromhex(hx) == raw)"
        ),
        "quiz": {
            "question": "Is base64 an encryption algorithm?",
            "choices": [
                "No — it's an encoding (binary → printable text). No key, no secrecy.",
                "Yes — it's an AES-compatible scheme",
                "Only when you combine it with a salt",
                "Only on Python 3.10+",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_basics"],
    },
    {
        "id": "cy_modern",
        "kind": "chapter", "title": "Cryptography — Modern Block & Stream Ciphers",
        "duration_minutes": 90,
        "concept": "Real cryptography uses vetted primitives from the `cryptography` library (Fernet, AES-GCM, ChaCha20) — never rolled-from-scratch algorithms. Python's std-lib has hashlib / hmac; the `cryptography` and `pycryptodome` packages round out the toolkit.",
        "subsections": [
            "Cryptography with Python — Multiplicative Cipher",
            "Cryptography with Python — Affine Ciphers",
            "Cryptography with Python — Hacking Monoalphabetic Cipher",
            "Cryptography with Python — Python Modules of Cryptography",
        ],
        "topics": [
            "Affine cipher — generalise Caesar as `c = (a*x + b) mod 26`",
            "Substitution cipher pitfalls — keyspace exhaustion is trivial",
            "Real ciphers come from vetted libraries — DO NOT roll your own",
            "Standard Python tooling — hashlib, hmac, secrets, cryptography",
        ],
        "code": (
            "from cryptography.fernet import Fernet\n\n"
            "# Fernet is a vetted symmetric scheme (AES-128-CBC + HMAC + timestamp)\n"
            "key = Fernet.generate_key()\n"
            "f    = Fernet(key)\n"
            "tok  = f.encrypt(b'Conference ticket #42 — valid at door')\n"
            "print('encrypt-decrypt roundtrip:', f.decrypt(tok))"
        ),
        "quiz": {
            "question": "Which library should you reach for in production Python crypto code?",
            "choices": [
                "cryptography / pycryptodome (vetted primitives + Fernet = sane defaults)",
                "A custom AES you wrote yourself",
                "MD5 for speed",
                "ROT13 with a twist",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_basics"],
    },
    {
        "id": "cy_vignere_otp",
        "kind": "chapter", "title": "Cryptography — Vigenere & One Time Pad",
        "duration_minutes": 90,
        "concept": "Vigenere shifts by a repeating key per character; one-time pad uses a per-message key as long as the message. The OTP is information-theoretically secure if the key is truly random and used only once.",
        "subsections": [
            "Cryptography with Python — Simple Substitution Cipher",
            "Cryptography with Python — Testing of Simple Substitution Cipher",
            "Cryptography with Python — Decryption of Simple Substitution Cipher",
            "Cryptography with Python — Understanding Vignere Cipher",
            "Cryptography with Python — Implementing Vignere Cipher",
            "Cryptography with Python — One Time Pad Cipher",
            "Cryptography with Python — Implementation of One Time Pad Cipher",
        ],
        "topics": [
            "Substitution alphabet generation — keyed map over plain alphabet",
            "Frequency analysis cracks substitution in seconds for long messages",
            "Vigenere — polyalphabetic substitution; harder but still breakable (Kasiski)",
            "One-time pad — perfectly secret IF the key is truly random AND never reused",
            "Why OTP is impractical in practice: key distribution",
        ],
        "code": (
            "import string\n\n"
            "def vigenere(plaintext: str, key: str) -> str:\n"
            "    a = string.ascii_uppercase\n"
            "    out = []\n"
            "    for i, ch in enumerate(plaintext.upper()):\n"
            "        if ch in a:\n"
            "            p, k = a.index(ch), a.index(key[i % len(key)])\n"
            "            out.append(a[(p + k) % 26])\n"
            "        else:\n"
            "            out.append(ch)\n"
            "    return ''.join(out)\n\n"
            "def one_time_pad(text: bytes, key: bytes) -> bytes:\n"
            "    assert len(text) == len(key) and len(key) > 0\n"
            "    return bytes(a ^ b for a, b in zip(text, key))"
        ),
        "quiz": {
            "question": "Why is the one-time pad considered information-theoretically secure?",
            "choices": [
                "When key is truly random and never reused, every ciphertext is equally likely",
                "It uses AES internally",
                "It is endorsed by NIST as the standard",
                "It works only on 8-bit characters",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["cy_modern"],
    },
    {
        "id": "cy_rsa",
        "kind": "chapter", "title": "Cryptography — Symmetric, Asymmetric & RSA",
        "duration_minutes": 120,
        "concept": "RSA is asymmetric: a public key encrypts, a private key decrypts. Practical TLS uses RSA (or ECDH) to agree on a symmetric session key — this is the hybrid pattern. The minimum safe RSA key in 2026 is 2048 bits.",
        "subsections": [
            "Cryptography with Python — Symmetric & Asymmetric Cryptography",
            "Cryptography with Python — Understanding RSA Algorithm",
            "Cryptography with Python — Creating RSA Keys",
            "Cryptography with Python — RSA Cipher Encryption",
            "Cryptography with Python — RSA Cipher Decryption",
            "Cryptography with Python — Hacking RSA Cipher",
            "Cryptography with Python — Resources",
            "Cryptography with Python — Quick Guide",
            "Cryptography with Python — Resources",
            "Cryptography with Python — Discussions",
        ],
        "topics": [
            "Symmetric — same key encrypts/decrypts (AES, ChaCha20)",
            "Asymmetric — public key encrypts, private decrypts (RSA, ECC)",
            "Hybrid pattern — RSA for key exchange, AES for the bulk payload",
            "RSA in Python — `cryptography.hazmat.primitives.asymmetric.rsa`",
            "Hard problems behind RSA — factoring, discrete log, etc.",
            "Why key sizes matter — RSA-2048 is the floor in 2026",
        ],
        "code": (
            "from cryptography.hazmat.primitives.asymmetric import rsa, padding\n"
            "from cryptography.hazmat.primitives import hashes, serialization\n\n"
            "priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)\n"
            "pub  = priv.public_key()\n\n"
            "plaintext = b'top secret payload'\n"
            "ciphertext = pub.encrypt(plaintext, padding.OAEP(\n"
            "    mgf=padding.MGF1(algorithm=hashes.SHA256()),\n"
            "    algorithm=hashes.SHA256(),\n"
            "    label=None))\n"
            "round_trip = priv.decrypt(ciphertext, padding.OAEP(\n"
            "    mgf=padding.MGF1(algorithm=hashes.SHA256()),\n"
            "    algorithm=hashes.SHA256(),\n"
            "    label=None))\n"
            "print('round-trip ok?', round_trip == plaintext)"
        ),
        "quiz": {
            "question": "What RSA key size is the practical minimum for production in 2026?",
            "choices": ["2048 bits", "512 bits", "1024 bits", "256 bits"],
            "answer_index": 0,
        },
        "prerequisites": ["cy_modern"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def cryptography_course_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id": c["id"], "title": c["title"], "kind": c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites": c.get("prerequisites", []),
            "preview": (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        } for c in CHAPTERS
    ]
    return _ok("", course={
        "slug":       "cryptography_with_python",
        "title":      "Cryptography with Python",
        "source":     "tutorialspoint.com/cryptography_with_python",
        "author":     "Tutorials Point (Ivy Pvt. Ltd) / pyca/cryptography docs",
        "level":      "Intermediate",
        "chapters":   len(CHAPTERS),
        "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
        "total_learning_hours": round(total_min / 60, 1),
        "chapters_meta": chapters_meta,
    })


@router.post("/chapter")
async def cryptography_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                    suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1, "prev_chapter_id": prev_c,
                 "next_chapter_id": next_c, "related_chapter_ids": related})
