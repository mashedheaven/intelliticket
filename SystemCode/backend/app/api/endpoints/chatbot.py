from fastapi import APIRouter
from typing import Dict

router = APIRouter()

# Health check
@router.get("/ping")
def ping() -> Dict[str, str]:
    return {"message": "pong"}

# Dummy classification test
@router.post("/classify-incident/")
def classify_incident_test():
    return {"category": "Test Category", "confidence": 0.99}

# Dummy chatbot response
@router.post("/chatbot-response/")
def get_chatbot_response_test():
    return {"response": "This is a test chatbot response."}

# Dummy clarification questions
@router.get("/clarification-questions/{category}")
def get_clarification_questions_test(category: str):
    return {
        "category": category,
        "questions": [
            "Can you clarify the issue further?",
            "When did the issue start?",
            "Have you tried restarting the system?"
        ]
    }
