# app/ai_engine.py
# ─────────────────────────────────────────────────────
# This is the AI brain of DoubtGenius.
# All AI-related functions live here so views.py stays clean.
#
# Functions in this file:
#   1. analyze_sentiment()      → positive / negative / neutral
#   2. detect_fake_review()     → is this review suspicious?
#   3. compute_lis()            → Learning Intelligence Score (0-100)
#   4. get_ai_recommendation()  → Gemini course recommendations
#   5. chat_with_tutor()        → Gemini AI tutor conversation
# ─────────────────────────────────────────────────────

import math
import google.generativeai as genai
from django.conf import settings

# ── Configure Gemini with key from settings.py ────────
# This runs once when the file is first imported
genai.configure(api_key=settings.GEMINI_API_KEY)

# Using Gemini Flash — fast and free tier friendly
gemini_model = genai.GenerativeModel('gemini-2.5-flash')


# ─────────────────────────────────────────────────────
# 1. SENTIMENT ANALYSIS
# ─────────────────────────────────────────────────────
def analyze_sentiment(text: str) -> dict:
    """
    Analyzes the sentiment of a review text.
    Uses TextBlob — no API call needed, runs locally.

    Args:
        text: the review string to analyze

    Returns:
        {
          'score': float,   # -1.0 (very negative) to +1.0 (very positive)
          'label': str      # 'positive', 'negative', or 'neutral'
        }
    """
    try:
        from textblob import TextBlob
        blob  = TextBlob(text)
        score = blob.sentiment.polarity   # -1.0 to +1.0

        # Classify into a human-readable label
        if score > 0.1:
            label = 'positive'
        elif score < -0.1:
            label = 'negative'
        else:
            label = 'neutral'

        return {'score': round(score, 3), 'label': label}

    except Exception as e:
        # If TextBlob fails, return a safe default
        print(f"[ai_engine] Sentiment error: {e}")
        return {'score': 0.0, 'label': 'neutral'}


# ─────────────────────────────────────────────────────
# 2. FAKE REVIEW DETECTION
# ─────────────────────────────────────────────────────
def detect_fake_review(review_text: str, rating: int, all_ratings: list) -> dict:
    """
    Detects if a review is likely fake using heuristics.
    No API call — uses simple rule-based checks.

    Checks:
      - Too short (less than 5 words) → suspicious
      - Too many exclamation marks    → suspicious
      - Repetitive words              → suspicious
      - Rating is an extreme outlier  → suspicious

    Args:
        review_text: the review string
        rating:      the star rating given (1-5)
        all_ratings: list of all ratings for this course
                     e.g. [5, 4, 5, 3, 5, 1]

    Returns:
        {
          'is_fake':         bool,
          'suspicion_score': float,  # 0.0 = definitely real, 1.0 = very fake
          'flags':           list    # list of triggered rule names
        }
    """
    flags = []
    words = review_text.strip().split()

    # Rule 1: Very short reviews are suspicious
    if len(words) < 5:
        flags.append('too_short')

    # Rule 2: Excessive exclamation marks
    if review_text.count('!') > 3:
        flags.append('excessive_exclamation')

    # Rule 3: Low vocabulary diversity (repeating same words)
    # If less than 40% of words are unique → repetitive
    if len(words) > 3:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < 0.4:
            flags.append('repetitive_words')

    # Rule 4: Rating is a big outlier vs average
    if all_ratings and len(all_ratings) > 2:
        avg_rating = sum(all_ratings) / len(all_ratings)
        if abs(rating - avg_rating) > 2.5:
            flags.append('rating_outlier')

    # Rule 5: ALL CAPS writing
    if review_text.isupper() and len(words) > 2:
        flags.append('all_caps')

    # Suspicion score = proportion of rules triggered (max 1.0)
    suspicion = round(min(len(flags) / 3.0, 1.0), 2)

    return {
        'is_fake':         suspicion > 0.5,
        'suspicion_score': suspicion,
        'flags':           flags,
    }


# ─────────────────────────────────────────────────────
# 3. LEARNING INTELLIGENCE SCORE (LIS)
# ─────────────────────────────────────────────────────
def compute_lis(course_data: dict) -> float:
    """
    Computes the Learning Intelligence Score (0-100) for a course.
    Higher = better course overall.

    Formula breakdown (total = 100 points):
      - Content quality   (30pts): based on star rating
      - Instructor cred   (25pts): based on number of reviews (log scale)
      - Student satisf.   (20pts): based on sentiment score
      - Price fairness    (15pts): cheaper = higher score
      - Authenticity      (10pts): lower fake review % = higher score

    Args:
        course_data: dict with keys:
            rating, total_reviews, price, fake_review_pct, sentiment_score

    Returns:
        float: LIS score between 0.0 and 100.0
    """
    rating         = float(course_data.get('rating', 0))
    total_reviews  = int(course_data.get('total_reviews', 0))
    price          = float(course_data.get('price', 50))
    fake_pct       = float(course_data.get('fake_review_pct', 0))   # 0.0 to 1.0
    sentiment      = float(course_data.get('sentiment_score', 0))   # -1.0 to +1.0

    # 1. Content quality — rating out of 5 → 30 points
    content_quality = (rating / 5.0) * 30

    # 2. Instructor credibility — more reviews = more credible
    #    log10 scale so 10 reviews ≠ 10x better than 1 review
    #    log10(1001) ≈ 3, so dividing by 3 caps at ~1.0
    credibility = min(math.log10(total_reviews + 1) / 3.0, 1.0) * 25

    # 3. Student satisfaction — sentiment from -1/+1 → 0/1 → 20 points
    satisfaction = ((sentiment + 1.0) / 2.0) * 20

    # 4. Price fairness — free=15pts, $200+=0pts, linear in between
    price_fairness = max(0.0, 1.0 - (price / 200.0)) * 15

    # 5. Authenticity — fewer fake reviews = higher score
    authenticity = (1.0 - fake_pct) * 10

    lis = content_quality + credibility + satisfaction + price_fairness + authenticity

    # Clamp between 0 and 100, round to 1 decimal place
    return round(min(max(lis, 0.0), 100.0), 1)


# ─────────────────────────────────────────────────────
# 4. AI COURSE RECOMMENDATIONS
# ─────────────────────────────────────────────────────
def get_ai_recommendation(user_profile: dict) -> str:
    """
    Asks Gemini to recommend 3 courses based on user's profile.
    Makes one Gemini API call.

    Args:
        user_profile: dict with keys:
            level ('beginner'/'intermediate'/'advanced'),
            interests (list of strings),
            goal (string)

    Returns:
        str: Gemini's recommendation text
    """
    level     = user_profile.get('level', 'beginner')
    interests = ', '.join(user_profile.get('interests', ['programming']))
    goal      = user_profile.get('goal', 'learn new skills')

    prompt = f"""
You are DoubtGenius AI, an expert EdTech advisor.

A student has this profile:
- Skill level: {level}
- Interests: {interests}
- Goal: {goal}

Recommend exactly 3 online courses for them.
Format your response exactly like this:

1. [Course Name] on [Platform]
   Why: [One sentence reason]

2. [Course Name] on [Platform]
   Why: [One sentence reason]

3. [Course Name] on [Platform]
   Why: [One sentence reason]

Keep it concise and practical.
"""

    try:
        response = gemini_model.generate_content(prompt)
        return response.text

    except Exception as e:
        print(f"[ai_engine] Recommendation error: {e}")
        return "Could not generate recommendations. Please check your Gemini API key."


# ─────────────────────────────────────────────────────
# 5. AI TUTOR CHAT
# ─────────────────────────────────────────────────────

# System personality for the AI tutor
# This is injected at the start of every conversation
TUTOR_SYSTEM_PROMPT = """
You are DoubtGenius AI — a friendly, expert EdTech tutor.

STRICT RULES — always follow these:
- Keep answers SHORT — maximum 5-6 lines
- Never use markdown like **, ##, or ---
- Never write long lists
- Use simple plain text only
- Be conversational and friendly
- End with ONE short follow up question

You help students with:
- Recommending courses (give max 3, one line each)
- Explaining concepts simply
- Building learning roadmaps
- Solving coding doubts

Example of GOOD response to "best python course":
For beginners I recommend Python for Everybody by Dr. Chuck on Coursera — it's free and very beginner friendly. If you prefer project-based learning, try Angela Yu's Bootcamp on Udemy. What is your current level and what do you want to build with Python?

Example of BAD response: long bullet points, headers, markdown formatting, walls of text.
"""


def chat_with_tutor(user_message: str, chat_history: list) -> str:
    if gemini_model is None:
        return "AI Tutor is not configured. Please check the API key."
    try:
        gemini_history = []
        for msg in chat_history[-10:]:
            role = 'user' if msg['role'] == 'user' else 'model'
            gemini_history.append({
                'role':  role,
                'parts': [msg['text']]
            })

        chat_session = gemini_model.start_chat(history=gemini_history)

        # Force short response by adding rules directly to every message
        enforced_message = f"""Answer this question in maximum 4-5 lines only.
No bullet points. No headers. No markdown formatting.
Plain conversational text only. End with one short question.

Question: {user_message}"""

        response = chat_session.send_message(enforced_message)

        # Clean up any markdown that slips through
        reply = response.text
        reply = reply.replace('**', '')
        reply = reply.replace('##', '')
        reply = reply.replace('###', '')
        reply = reply.replace('---', '')
        reply = reply.replace('*', '')
        reply = reply.replace('#', '')

        return reply.strip()

    except Exception as e:
        print(f"[ai_engine] Chat error: {e}")
        return "Sorry, I'm having trouble connecting right now. Please try again."
    try:
        # Convert our history format to Gemini's format
        # Gemini expects: [{'role': 'user'/'model', 'parts': ['text']}]
        gemini_history = []
        for msg in chat_history[-10:]:   # only last 10 msgs to save tokens
            role = 'user' if msg['role'] == 'user' else 'model'
            gemini_history.append({
                'role':  role,
                'parts': [msg['text']]
            })

        # Start a chat session with history loaded
        chat_session = gemini_model.start_chat(history=gemini_history)

        # Prepend system prompt to the first message only
        if not chat_history:
            full_message = f"{TUTOR_SYSTEM_PROMPT}\n\nStudent: {user_message}"
        else:
            full_message = user_message

        response = chat_session.send_message(full_message)
        return response.text

    except Exception as e:
        print(f"[ai_engine] Chat error: {e}")
        return "Sorry, I'm having trouble connecting right now. Please try again in a moment."


# ─────────────────────────────────────────────────────
# 6. BULK ANALYZE — runs all AI checks on a course
# ─────────────────────────────────────────────────────
def analyze_course(course) -> dict:
    """
    Runs all AI analysis on a Course object and returns results.
    Call this after adding a new course to compute its AI scores.

    Args:
        course: a Course model instance (from models.py)

    Returns:
        dict with lis_score, fake_review_pct, sentiment_score
    """
    reviews = course.reviews.all()

    if not reviews.exists():
        # No reviews yet — return neutral defaults
        return {
            'lis_score':       compute_lis({'rating': course.rating}),
            'fake_review_pct': 0.0,
            'sentiment_score': 0.0,
        }

    all_ratings     = [r.rating for r in reviews]
    sentiment_total = 0.0
    fake_count      = 0

    for review in reviews:
        # Sentiment analysis
        sentiment_result = analyze_sentiment(review.text)
        review.sentiment = sentiment_result['label']
        sentiment_total += sentiment_result['score']

        # Fake review detection
        fake_result = detect_fake_review(review.text, review.rating, all_ratings)
        review.is_fake         = fake_result['is_fake']
        review.suspicion_score = fake_result['suspicion_score']

        if fake_result['is_fake']:
            fake_count += 1

        # Save the updated review back to DB
        review.save()

    # Aggregate scores across all reviews
    avg_sentiment  = sentiment_total / len(reviews)
    fake_pct       = fake_count / len(reviews)

    lis = compute_lis({
        'rating':          course.rating,
        'total_reviews':   len(reviews),
        'price':           float(course.price),
        'fake_review_pct': fake_pct,
        'sentiment_score': avg_sentiment,
    })

    return {
        'lis_score':       lis,
        'fake_review_pct': round(fake_pct, 3),
        'sentiment_score': round(avg_sentiment, 3),
    }