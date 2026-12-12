
import re
import json
import math


# ==========================================
# MOCK AI - TEXT PROCESSING
# ==========================================

def generate_summary(text: str) -> str:
    """Generate a short complaint summary."""

    words = text.split()

    return " ".join(words[:12])


def detect_sentiment(text: str) -> str:
    """Detect complaint sentiment using simple keywords."""

    text = text.lower()

    negative_words = [
        "bad", "poor", "rude", "dirty",
        "late", "watery", "unhappy",
        "wrong", "unfair", "disappointed"
    ]

    positive_words = [
        "good", "great", "excellent",
        "happy", "helpful", "fresh"
    ]

    if any(word in text for word in negative_words):
        return "negative"

    if any(word in text for word in positive_words):
        return "positive"

    return "neutral"


# ==========================================
# COMPLAINT CATEGORY CLASSIFICATION
# ==========================================

def detect_category(text: str) -> str:

    text = text.lower()

    keywords = {
        "quality": [
            "watery", "stale", "spoiled", "fresh",
            "taste", "quality", "smell", "expired"
        ],

        "delay": [
            "waiting", "late", "delay", "pickup",
            "slot", "time", "wait"
        ],

        "billing": [
            "bill", "billing", "price", "charge",
            "payment", "refund", "amount", "cost"
        ],

        "staff": [
            "staff", "rude", "behaviour",
            "behavior", "employee", "counter"
        ],

        "hygiene": [
            "dirty", "unclean", "hygiene",
            "clean", "health", "sticky",
            "sanitation"
        ]
    }

    scores = {}

    for category, words in keywords.items():
        scores[category] = sum(
            1 for word in words if word in text
        )

    best_category = max(scores, key=scores.get)

    if scores[best_category] == 0:
        return "other"

    return best_category


# ==========================================
# COMPLAINT PRIORITY DETECTION
# ==========================================

def detect_priority(text: str) -> str:

    text = text.lower()

    high_priority_words = [
        "health", "safety", "food poisoning",
        "allergic", "contaminated", "dangerous",
        "urgent"
    ]

    medium_priority_words = [
    "refund", "billing", "bill", "wrong charge",
    "overcharged", "payment", "price", "charge",
    "amount", "cost"
]

    if any(word in text for word in high_priority_words):
        return "P1"

    if any(word in text for word in medium_priority_words):
        return "P2"

    return "P3"


# ==========================================
# EMBEDDING GENERATION
# ==========================================

def generate_embedding(text: str) -> list:

    import hashlib

    words = re.findall(r"\b[a-z]+\b", text.lower())

    vector = [0.0] * 128

    for word in words:
        # Generate a consistent number for each word
        word_hash = hashlib.sha256(
            word.encode("utf-8")
        ).hexdigest()

        index = int(word_hash[:8], 16) % 128

        vector[index] += 1

    # Normalize the vector
    magnitude = math.sqrt(
        sum(value * value for value in vector)
    )

    if magnitude > 0:
        vector = [
            value / magnitude for value in vector
        ]

    return vector

# ==========================================
# COSINE SIMILARITY
# ==========================================

def calculate_similarity(
    embedding1: list,
    embedding2: list
) -> float:

    dot_product = sum(
        a * b for a, b in zip(embedding1, embedding2)
    )

    magnitude1 = math.sqrt(
        sum(a * a for a in embedding1)
    )

    magnitude2 = math.sqrt(
        sum(b * b for b in embedding2)
    )

    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0

    return dot_product / (magnitude1 * magnitude2)


# ==========================================
# COMPLETE COMPLAINT ANALYSIS
# ==========================================

def analyze_complaint(text: str) -> dict:

    category = detect_category(text)
    priority = detect_priority(text)
    sentiment = detect_sentiment(text)
    summary = generate_summary(text)
    embedding = generate_embedding(text)

    return {
        "category": category,
        "priority": priority,
        "sentiment": sentiment,
        "summary": summary,
        "needs_review": category == "other",
        "embedding": json.dumps(embedding)
    }
