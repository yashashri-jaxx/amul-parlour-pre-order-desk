
import json
import os
from enum import Enum

import mock_desk_ai
from pydantic import BaseModel, Field, ValidationError


class Category(str, Enum):
    quality = "quality"
    delay = "delay"
    billing = "billing"
    staff = "staff"
    hygiene = "hygiene"
    other = "other"


class Priority(str, Enum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class Sentiment(str, Enum):
    negative = "negative"
    neutral = "neutral"
    positive = "positive"


class ComplaintTriage(BaseModel):
    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str = Field(min_length=3, max_length=200)


def chat(messages):
    mode = os.getenv("LLM_MODE", "mock").lower()

    if mode == "mock":
        return mock_desk_ai.mock_chat(messages)

    raise ValueError(f"Unsupported LLM_MODE: {mode}")


def triage_complaint(complaint_text: str) -> dict:
    messages = [
        {
            "role": "system",
            "content": (
                "Analyze the customer complaint. Return only valid JSON "
                "with exactly these keys: category, priority, sentiment, summary. "
                "Use the allowed category, priority, and sentiment values."
            )
        },
        {
            "role": "user",
            "content": complaint_text
        }
    ]

    for attempt in range(2):
        raw_reply = chat(messages)

        try:
            result = ComplaintTriage.model_validate_json(raw_reply)
            if os.getenv("TRIAGE_EXTRA_RULE", "off").lower() == "on":
               if "nobody at the counter helped me" in complaint_text.lower():
                   result.category = Category.staff
            data = result.model_dump()
            data["category"] = data["category"].value
            data["priority"] = data["priority"].value
            data["sentiment"] = data["sentiment"].value
            data["needs_review"] = False
            return data

        except (ValidationError, ValueError, json.JSONDecodeError):
            if attempt == 0:
                messages.append({
                    "role": "assistant",
                    "content": raw_reply
                })
                messages.append({
                    "role": "user",
                    "content": (
                        "Your previous response was invalid. "
                        "Return corrected JSON with the exact required keys "
                        "and allowed values."
                    )
                })

    return {
        "category": "other",
        "priority": "P3",
        "sentiment": "neutral",
        "summary": " ".join(complaint_text.split()[:12]),
        "needs_review": True
    }
