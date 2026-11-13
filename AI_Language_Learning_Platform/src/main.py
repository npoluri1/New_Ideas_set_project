from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Language Learning Platform", version="1.0.0")
app.include_router(tech_router)

class AssessRequest(BaseModel):
    learner_id: str
    language: str
    native_language: str
    skill_tests: Optional[dict] = None

class PracticeRequest(BaseModel):
    learner_id: str
    language: str
    focus_area: str
    duration_minutes: int = 15
    difficulty: Optional[str] = "adaptive"

class SpeechRequest(BaseModel):
    learner_id: str
    language: str
    audio_content: str
    expected_text: Optional[str] = None

class TranslateRequest(BaseModel):
    text: str
    source_language: str
    target_language: str

class PronunciationRequest(BaseModel):
    word: str
    language: str
    audio_content: str

@app.post("/api/v1/language/assess")
async def assess_level(req: AssessRequest):
    return {
        "status": "success",
        "result": {
            "assessment_id": str(uuid.uuid4()),
            "learner_id": req.learner_id,
            "overall_level": "B1 (Intermediate)",
            "cefr_level": "B1",
            "skill_breakdown": {
                "reading": "B2", "writing": "B1", "listening": "B1", "speaking": "A2"
            },
            "vocabulary_estimate": 2500,
            "recommended_focus": "Speaking practice"
        }
    }

@app.post("/api/v1/language/practice")
async def create_practice(req: PracticeRequest):
    return {
        "status": "success",
        "result": {
            "session_id": str(uuid.uuid4()),
            "focus_area": req.focus_area,
            "activities": [
                {"type": "vocabulary", "words": ["apple", "book", "computer"], "count": 10},
                {"type": "dialogue", "scenario": "Ordering food", "turns": 6},
                {"type": "grammar", "topic": "Present Perfect Tense", "exercises": 5}
            ],
            "estimated_duration_min": req.duration_minutes
        }
    }

@app.post("/api/v1/language/speech")
async def process_speech(req: SpeechRequest):
    return {
        "status": "success",
        "result": {
            "transcription": "I would like to order a coffee please",
            "confidence": 0.92,
            "pronunciation_score": 78.5,
            "fluency_score": 82.0,
            "errors": [{"word": "order", "expected": "ˈɔːrdər", "actual": "ˈɔːrdə"}],
            "corrected": False,
            "feedback": "Good pronunciation overall. Work on the 'r' sound at end of 'order'."
        }
    }

@app.get("/api/v1/language/translate")
async def translate(req: TranslateRequest):
    return {
        "status": "success",
        "result": {
            "translated_text": "你好，世界！" if req.target_language == "zh" else "Halo, dunia!" if req.target_language == "ms" else "வணக்கம், உலகம்!",
            "source_language": req.source_language,
            "target_language": req.target_language,
            "confidence": 0.95,
            "alternatives": ["你好世界", "世界，你好"]
        }
    }

@app.post("/api/v1/language/vocabulary")
async def manage_vocabulary(learner_id: str, language: str, words: List[str]):
    return {
        "status": "success",
        "result": {
            "learner_id": learner_id,
            "words_added": len(words),
            "total_vocabulary": 1250,
            "review_due": 45,
            "next_review": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/language/exercise")
async def get_exercises(language: str, level: str, exercise_type: str = "mixed"):
    return {
        "status": "success",
        "result": {
            "exercises": [
                {"id": "EX-001", "type": "fill_blank", "question": "I ___ to school yesterday.", "options": ["go", "went", "gone"], "answer": "went"},
                {"id": "EX-002", "type": "multiple_choice", "question": "Choose the correct preposition: He is good ___ playing chess.", "options": ["at", "in", "on"], "answer": "at"}
            ],
            "total": 10,
            "difficulty": level
        }
    }

@app.post("/api/v1/language/pronounce")
async def check_pronunciation(req: PronunciationRequest):
    return {
        "status": "success",
        "result": {
            "word": req.word,
            "ipa_target": "prəˈnʌnsieɪʃən",
            "ipa_actual": "prəˈnʌnsieɪʃn",
            "accuracy": 85.5,
            "phoneme_errors": [{"expected": "ʃ", "actual": "s", "position": 7}],
            "tips": ["Relax your tongue for the 'sh' sound"],
            "pass": True
        }
    }

@app.get("/api/v1/language/progress")
async def get_progress(learner_id: str, language: str):
    return {
        "status": "success",
        "result": {
            "learner_id": learner_id,
            "language": language,
            "days_studied": 45,
            "streak": 12,
            "words_learned": 1250,
            "hours_practiced": 28.5,
            "level_history": [
                {"date": "2026-04-01", "level": "A2"},
                {"date": "2026-05-01", "level": "B1"}
            ],
            "weekly_activity": [5, 7, 6, 3, 4, 6, 5]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8271)
