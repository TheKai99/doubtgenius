# app/admin.py
# Registers all models with Django's admin panel
# After this you can add/edit/delete data at /admin

from django.contrib import admin
from .models import Course, Review, UserProfile, ChatMessage


# ── Course Admin ──────────────────────────────────────
@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    # Columns shown in the list view
    list_display  = ['title', 'platform', 'difficulty', 'rating',
                     'lis_score', 'fake_review_pct', 'created_at']
    # Filters on the right sidebar
    list_filter   = ['platform', 'difficulty']
    # Search box at the top
    search_fields = ['title', 'instructor', 'description']
    # Makes lis_score, fake_review_pct read-only (set by AI)
    readonly_fields = ['lis_score', 'fake_review_pct', 'sentiment_score']


# ── Review Admin ──────────────────────────────────────
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display  = ['reviewer', 'course', 'rating', 'sentiment',
                     'is_fake', 'suspicion_score', 'created_at']
    list_filter   = ['sentiment', 'is_fake']
    search_fields = ['reviewer', 'text']
    readonly_fields = ['is_fake', 'suspicion_score', 'sentiment']


# ── UserProfile Admin ─────────────────────────────────
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display  = ['user', 'level', 'goal', 'created_at']
    list_filter   = ['level']
    search_fields = ['user__username', 'goal']


# ── ChatMessage Admin ─────────────────────────────────
@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display  = ['role', 'user', 'session_key',
                     'created_at']
    list_filter   = ['role']
    search_fields = ['message']
    # Chat messages should never be edited manually
    readonly_fields = ['role', 'message', 'user', 'session_key', 'created_at']