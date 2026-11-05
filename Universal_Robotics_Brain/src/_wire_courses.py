#!/usr/bin/env python3
"""Surgically append the 5 new course API methods to client.ts and extend
COURSE_API_MAP + COURSE_CHAPTER_MAP in PythonHub.tsx.

Avoids JSON-encoding headaches (em-dashes / curly braces) that
str_replace can hit, by doing byte-level text surgery in Python.
"""
from pathlib import Path

CLIENT_TS = Path("frontend/src/api/client.ts")
PYHUB_TSX = Path("frontend/src/pages/PythonHub.tsx")

# ── 1. Append the 10 new API methods to client.ts after pythonBs4Chapter ──
client_text = CLIENT_TS.read_text(encoding="utf-8")
needle = "apiPost('/api/v1/learn/python/bs4-course/chapter', body),\n"
assert client_text.count(needle) == 1, f"expected 1 anchor in client.ts; got {client_text.count(needle)}"
INSERT = (
    "  pythonBehaveCourse:    () =>\n"
    "    apiPost('/api/v1/learn/python/behave-course', {}),\n"
    "  pythonBehaveChapter:   (body: { id: string }) =>\n"
    "    apiPost('/api/v1/learn/python/behave-course/chapter', body),\n"
    "  pythonBiopythonCourse: () =>\n"
    "    apiPost('/api/v1/learn/python/biopython-course', {}),\n"
    "  pythonBiopythonChapter:(body: { id: string }) =>\n"
    "    apiPost('/api/v1/learn/python/biopython-course/chapter', body),\n"
    "  pythonBokehCourse:     () =>\n"
    "    apiPost('/api/v1/learn/python/bokeh-course', {}),\n"
    "  pythonBokehChapter:    (body: { id: string }) =>\n"
    "    apiPost('/api/v1/learn/python/bokeh-course/chapter', body),\n"
    "  pythonConcurrencyCourse:  () =>\n"
    "    apiPost('/api/v1/learn/python/concurrency-course', {}),\n"
    "  pythonConcurrencyChapter:(body: { id: string }) =>\n"
    "    apiPost('/api/v1/learn/python/concurrency-course/chapter', body),\n"
    "  pythonCryptographyCourse:  () =>\n"
    "    apiPost('/api/v1/learn/python/cryptography-course', {}),\n"
    "  pythonCryptographyChapter:(body: { id: string }) =>\n"
    "    apiPost('/api/v1/learn/python/cryptography-course/chapter', body),\n"
)
client_text = client_text.replace(needle, needle + INSERT, 1)
CLIENT_TS.write_text(client_text, encoding="utf-8")
print("client.ts: +10 methods appended (behave/biopython/bokeh/concurrency/cryptography)")

# ── 2. Replace the COURSE_API_MAP / COURSE_CHAPTER_MAP block in PythonHub.tsx ──
hub_text = PYHUB_TSX.read_text(encoding="utf-8")
new_block = (
    "const COURSE_API_MAP: Record<string, () => Promise<any>> = {\n"
    "  ai_with_python:           API.pythonAICourse,\n"
    "  beautifulsoup:            API.pythonBs4Course,\n"
    "  behave:                   API.pythonBehaveCourse,\n"
    "  biopython:                API.pythonBiopythonCourse,\n"
    "  bokeh:                    API.pythonBokehCourse,\n"
    "  concurrency_with_python:  API.pythonConcurrencyCourse,\n"
    "  cryptography_with_python: API.pythonCryptographyCourse,\n"
    "};\n"
    "const COURSE_CHAPTER_MAP: Record<string, (body: { id: string }) => Promise<any>> = {\n"
    "  ai_with_python:           API.pythonAIChapter,\n"
    "  beautifulsoup:            API.pythonBs4Chapter,\n"
    "  behave:                   API.pythonBehaveChapter,\n"
    "  biopython:                API.pythonBiopythonChapter,\n"
    "  bokeh:                    API.pythonBokehChapter,\n"
    "  concurrency_with_python:  API.pythonConcurrencyChapter,\n"
    "  cryptography_with_python: API.pythonCryptographyChapter,\n"
    "};\n"
)

# We replace whatever existed between the two stale anchors.
import re
hub_text_new = re.sub(
    r'const COURSE_API_MAP: Record<string, \(\) => Promise<any>> = \{[\s\S]*?\};\nconst COURSE_CHAPTER_MAP: Record<string, \(body: \{ id: string \}\) => Promise<any>> = \{[\s\S]*?\};\n',
    new_block,
    hub_text,
    count=1,
)
if hub_text_new == hub_text:
    print("WARNING: COURSE_API_MAP/CHAPTER_MAP regex did not match in PythonHub.tsx (already current?)")
else:
    PYHUB_TSX.write_text(hub_text_new, encoding="utf-8")
    print("PythonHub.tsx: COURSE_API_MAP + COURSE_CHAPTER_MAP updated to 7 course slugs")
