# app/models.py
# Defines all database tables for DoubtGenius AI
# Each class = one table in SQLite

from django.db import models
from django.contrib.auth.models import User


# ── Course Table ──────────────────────────────────────
# Stores every course fetched/added to the platform
class Course(models.Model):

    # Difficulty level choices
    DIFFICULTY_CHOICES = [
        ('beginner',     'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced',     'Advanced'),
    ]

    # Platform choices (mock data for now)
    PLATFORM_CHOICES = [
        ('udemy',    'Udemy'),
        ('coursera', 'Coursera'),
        ('edx',      'edX'),
        ('youtube',  'YouTube'),
        ('other',    'Other'),
    ]

    title         = models.CharField(max_length=200)
    instructor    = models.CharField(max_length=100)
    platform      = models.CharField(max_length=20, choices=PLATFORM_CHOICES, default='udemy')
    price         = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    rating        = models.FloatField(default=0)        # 0.0 to 5.0
    total_reviews = models.IntegerField(default=0)
    duration_hrs  = models.FloatField(default=0)        # e.g. 12.5 hours
    difficulty    = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='beginner')
    description   = models.TextField(blank=True)
    thumbnail_url = models.URLField(blank=True)         # link to course image
    course_url    = models.URLField(blank=True)         # link to actual course
    skills        = models.JSONField(default=list)      # e.g. ["Python", "ML"]

    # AI-computed fields — filled by ai_engine.py
    lis_score        = models.FloatField(default=0)     # Learning Intelligence Score 0-100
    fake_review_pct  = models.FloatField(default=0)     # % of suspicious reviews (0.0-1.0)
    sentiment_score  = models.FloatField(default=0)     # overall sentiment -1.0 to +1.0

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-lis_score']   # highest LIS score shown first

    def __str__(self):
        return f"{self.title} ({self.platform})"


# ── Review Table ──────────────────────────────────────
# Stores individual reviews for each course
class Review(models.Model):

    SENTIMENT_CHOICES = [
        ('positive', 'Positive'),
        ('negative', 'Negative'),
        ('neutral',  'Neutral'),
    ]

    # Links to Course — if course deleted, reviews deleted too
    course     = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='reviews'   # lets us do course.reviews.all()
    )
    reviewer   = models.CharField(max_length=100, default='Anonymous')
    text       = models.TextField()
    rating     = models.IntegerField(default=5)         # 1 to 5 stars

    # AI-computed fields — filled by ai_engine.py
    is_fake         = models.BooleanField(default=False)
    suspicion_score = models.FloatField(default=0)      # 0.0 = real, 1.0 = very suspicious
    sentiment       = models.CharField(
        max_length=20,
        choices=SENTIMENT_CHOICES,
        default='neutral'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Review by {self.reviewer} on {self.course.title}"


# ── UserProfile Table ─────────────────────────────────
# Extends Django's built-in User with extra learning info
class UserProfile(models.Model):

    LEVEL_CHOICES = [
        ('beginner',     'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced',     'Advanced'),
    ]

    # One profile per user — if user deleted, profile deleted too
    user  = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'   # lets us do user.profile
    )
    level         = models.CharField(max_length=20, choices=LEVEL_CHOICES, default='beginner')
    interests     = models.JSONField(default=list)      # e.g. ["Python", "Web Dev"]
    goal          = models.TextField(blank=True)        # e.g. "get a job as ML engineer"
    avatar_url    = models.URLField(blank=True)

    # Tracks which courses user has viewed/saved
    saved_courses = models.ManyToManyField(
        Course,
        blank=True,
        related_name='saved_by'  # lets us do course.saved_by.all()
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s profile"


# ── ChatMessage Table ─────────────────────────────────
# Stores every AI tutor conversation message
class ChatMessage(models.Model):

    ROLE_CHOICES = [
        ('user',      'User'),
        ('assistant', 'Assistant'),   # Gemini AI response
    ]

    # If user is logged in, link message to them (optional)
    user      = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='chat_messages'
    )
    role      = models.CharField(max_length=20, choices=ROLE_CHOICES)
    message   = models.TextField()
    # Session key for guests (not logged in)
    session_key = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']   # oldest message first

    def __str__(self):
        return f"{self.role}: {self.message[:50]}"