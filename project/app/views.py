# app/views.py
# ─────────────────────────────────────────────────────
# All view functions for DoubtGenius AI
# Each function handles one page or one API endpoint
#
# Page views    → render an HTML template
# API views     → return JSON (called by JavaScript)
# ─────────────────────────────────────────────────────

import json
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q

from .models import Course, Review, UserProfile, ChatMessage
from .ai_engine import (
    chat_with_tutor,
    get_ai_recommendation,
    analyze_course,
    compute_lis,
)


# ─────────────────────────────────────────────────────
# HELPER — get or create UserProfile
# ─────────────────────────────────────────────────────
def get_or_create_profile(user):
    """
    Returns the UserProfile for a user.
    Creates one automatically if it doesn't exist yet.
    """
    profile, created = UserProfile.objects.get_or_create(user=user)
    return profile


# ─────────────────────────────────────────────────────
# PAGE VIEWS
# ─────────────────────────────────────────────────────

def landing(request):
    """
    Home page — shown to everyone including guests.
    Passes top 3 courses to display in hero section.
    """
    # Get top 3 courses by LIS score for the landing page
    top_courses = Course.objects.all().order_by('-lis_score')[:3]

    context = {
        'top_courses': top_courses,
        'total_courses': Course.objects.count(),
    }
    return render(request, 'landing.html', context)


def dashboard(request):
    """
    Main dashboard — shows stats, top courses, and AI insights.
    Works for both logged-in users and guests.
    """
    # Overall platform stats
    total_courses  = Course.objects.count()
    total_reviews  = Review.objects.count()
    fake_reviews   = Review.objects.filter(is_fake=True).count()

    # Top 6 courses by LIS score
    top_courses = Course.objects.all().order_by('-lis_score')[:6]

    # Courses by platform for the chart
    platforms = ['udemy', 'coursera', 'edx', 'youtube']
    platform_counts = {
        p: Course.objects.filter(platform=p).count()
        for p in platforms
    }

    context = {
        'total_courses':   total_courses,
        'total_reviews':   total_reviews,
        'fake_reviews':    fake_reviews,
        'top_courses':     top_courses,
        'platform_counts': platform_counts,
    }
    return render(request, 'dashboard.html', context)


def course_list(request):
    """
    Course explorer page — search, filter, and browse all courses.
    Supports GET parameters: ?search=python&difficulty=beginner&platform=udemy
    """
    courses = Course.objects.all()

    # Search by title or instructor
    search = request.GET.get('search', '').strip()
    if search:
        courses = courses.filter(
            Q(title__icontains=search) |
            Q(instructor__icontains=search) |
            Q(description__icontains=search)
        )

    # Filter by difficulty
    difficulty = request.GET.get('difficulty', '')
    if difficulty:
        courses = courses.filter(difficulty=difficulty)

    # Filter by platform
    platform = request.GET.get('platform', '')
    if platform:
        courses = courses.filter(platform=platform)

    # Sort options
    sort = request.GET.get('sort', '-lis_score')
    allowed_sorts = [
        '-lis_score', 'lis_score',
        '-rating', 'rating',
        'price', '-price',
        '-created_at',
    ]
    if sort in allowed_sorts:
        courses = courses.order_by(sort)

    context = {
        'courses':    courses,
        'search':     search,
        'difficulty': difficulty,
        'platform':   platform,
        'sort':       sort,
        'count':      courses.count(),
    }
    return render(request, 'courses.html', context)


def course_detail(request, pk):
    course  = get_object_or_404(Course, pk=pk)
    reviews = course.reviews.all().order_by('-created_at')
    real_reviews = reviews.filter(is_fake=False)
    fake_reviews = reviews.filter(is_fake=True)

    # Build LIS breakdown for the progress bars
    import math
    breakdown = [
        ('Content',     round((course.rating / 5.0) * 30, 1)),
        ('Credibility', round(min(math.log10(course.total_reviews + 1) / 3.0, 1.0) * 25, 1)),
        ('Sentiment',   round(((course.sentiment_score + 1.0) / 2.0) * 20, 1)),
        ('Price',       round(max(0.0, 1.0 - (float(course.price) / 200.0)) * 15, 1)),
        ('Authenticity',round((1.0 - course.fake_review_pct) * 10, 1)),
    ]

    context = {
        'course':       course,
        'reviews':      reviews,
        'real_reviews': real_reviews,
        'fake_reviews': fake_reviews,
        'review_count': reviews.count(),
        'breakdown':    breakdown,
    }
    return render(request, 'course_detail.html', context)

def compare(request):
    """
    Course comparison page.
    Accepts ?course1=1&course2=2 in the URL to compare two courses.
    """
    course1 = None
    course2 = None

    # Get course IDs from URL parameters
    id1 = request.GET.get('course1')
    id2 = request.GET.get('course2')

    if id1:
        course1 = Course.objects.filter(pk=id1).first()
    if id2:
        course2 = Course.objects.filter(pk=id2).first()

    # All courses for the dropdown selectors
    all_courses = Course.objects.all().order_by('title')

    context = {
        'course1':     course1,
        'course2':     course2,
        'all_courses': all_courses,
    }
    return render(request, 'compare.html', context)


def analytics(request):
    """
    Analytics page — shows platform-wide AI insights,
    LIS distributions, fake review stats, sentiment breakdown.
    """
    # Sentiment breakdown counts
    positive = Review.objects.filter(sentiment='positive').count()
    negative = Review.objects.filter(sentiment='negative').count()
    neutral  = Review.objects.filter(sentiment='neutral').count()

    # LIS score ranges for histogram
    lis_ranges = {
        '0-25':   Course.objects.filter(lis_score__lt=25).count(),
        '25-50':  Course.objects.filter(
                      lis_score__gte=25, lis_score__lt=50).count(),
        '50-75':  Course.objects.filter(
                      lis_score__gte=50, lis_score__lt=75).count(),
        '75-100': Course.objects.filter(lis_score__gte=75).count(),
    }

    # Top and bottom courses
    top_courses    = Course.objects.order_by('-lis_score')[:5]
    bottom_courses = Course.objects.order_by('lis_score')[:5]

    context = {
        'positive':      positive,
        'negative':      negative,
        'neutral':       neutral,
        'lis_ranges':    lis_ranges,
        'top_courses':   top_courses,
        'bottom_courses':bottom_courses,
        'total_fake':    Review.objects.filter(is_fake=True).count(),
        'total_reviews': Review.objects.count(),
    }
    return render(request, 'analytics.html', context)


def tutor_chat(request):
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key

    if request.user.is_authenticated:
        history = ChatMessage.objects.filter(
            user=request.user
        ).order_by('-created_at')[:20]
    else:
        history = ChatMessage.objects.filter(
            session_key=session_key
        ).order_by('-created_at')[:20]

    context = {
        'history': reversed(list(history)),
        # Add this list — replaces the broken split filter
        'suggestions': [
            'What is machine learning?',
            'Best Python course for beginners',
            'How do I start web development?',
            'Explain recursion simply',
        ]
    }
    return render(request, 'chat.html', context)
@login_required
def profile(request):
    """
    User profile and learning path page.
    login_required means guests are redirected to login page.
    """
    user_profile = get_or_create_profile(request.user)

    # Handle profile update form submission
    if request.method == 'POST':
        user_profile.level    = request.POST.get('level', 'beginner')
        user_profile.goal     = request.POST.get('goal', '')
        interests_raw         = request.POST.get('interests', '')
        # Convert comma-separated string to list
        user_profile.interests = [
            i.strip() for i in interests_raw.split(',') if i.strip()
        ]
        user_profile.save()
        return redirect('profile')

    # Get AI recommendations based on profile
    recommendations = None
    if user_profile.interests:
        recommendations = get_ai_recommendation({
            'level':     user_profile.level,
            'interests': user_profile.interests,
            'goal':      user_profile.goal,
        })

    context = {
        'profile':         user_profile,
        'recommendations': recommendations,
        'saved_courses':   user_profile.saved_courses.all(),
        'interests_str':   ', '.join(user_profile.interests),
    }
    return render(request, 'profile.html', context)


# ─────────────────────────────────────────────────────
# AUTH VIEWS
# ─────────────────────────────────────────────────────

def login_view(request):
    """Handles login form submission."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user     = authenticate(request, username=username, password=password)

        if user:
            login(request, user)
            # Go to page user was trying to visit, or dashboard
            next_url = request.GET.get('next', 'dashboard')
            return redirect(next_url)
        else:
            error = 'Invalid username or password'

    return render(request, 'login.html', {'error': error})


def logout_view(request):
    """Logs the user out and redirects to landing page."""
    logout(request)
    return redirect('landing')


def register_view(request):
    """Handles new user registration."""
    if request.user.is_authenticated:
        return redirect('dashboard')

    error = None
    if request.method == 'POST':
        username  = request.POST.get('username')
        email     = request.POST.get('email', '')
        password  = request.POST.get('password')
        password2 = request.POST.get('password2')

        if password != password2:
            error = 'Passwords do not match'
        elif User.objects.filter(username=username).exists():
            error = 'Username already taken'
        else:
            # Create user and their profile
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )
            # Auto-create a blank profile
            UserProfile.objects.create(user=user)
            # Log them in immediately
            login(request, user)
            return redirect('dashboard')

    return render(request, 'register.html', {'error': error})


# ─────────────────────────────────────────────────────
# API VIEWS — return JSON, called by JavaScript
# ─────────────────────────────────────────────────────

def api_courses(request):
    """
    GET /api/courses/
    Returns all courses as JSON.
    JavaScript uses this to dynamically filter/search.
    """
    courses = Course.objects.all().values(
        'id', 'title', 'instructor', 'platform',
        'price', 'rating', 'difficulty',
        'lis_score', 'fake_review_pct', 'thumbnail_url'
    )
    return JsonResponse({'courses': list(courses)})


def api_course_detail(request, pk):
    """
    GET /api/courses/<id>/
    Returns full details of one course as JSON.
    """
    course  = get_object_or_404(Course, pk=pk)
    reviews = list(course.reviews.values(
        'reviewer', 'text', 'rating', 'sentiment', 'is_fake'
    ))

    data = {
        'id':              course.pk,
        'title':           course.title,
        'instructor':      course.instructor,
        'platform':        course.platform,
        'price':           float(course.price),
        'rating':          course.rating,
        'difficulty':      course.difficulty,
        'lis_score':       course.lis_score,
        'fake_review_pct': course.fake_review_pct,
        'sentiment_score': course.sentiment_score,
        'skills':          course.skills,
        'description':     course.description,
        'reviews':         reviews,
    }
    return JsonResponse(data)


@csrf_exempt
@require_http_methods(['POST'])
def api_chat(request):
    """
    POST /api/chat/
    Receives a message from the chat UI,
    sends it to Gemini, returns AI reply as JSON.

    Request body (JSON):
        { "message": "What is Python?", "history": [...] }

    Response:
        { "reply": "Python is ..." }
    """
    try:
        body    = json.loads(request.body)
        message = body.get('message', '').strip()
        history = body.get('history', [])

        if not message:
            return JsonResponse({'error': 'Message is empty'}, status=400)

        # Get AI reply from ai_engine
        reply = chat_with_tutor(message, history)

        # Save message + reply to database
        session_key = request.session.session_key or ''
        user        = request.user if request.user.is_authenticated else None

        ChatMessage.objects.create(
            user=user, session_key=session_key,
            role='user', message=message
        )
        ChatMessage.objects.create(
            user=user, session_key=session_key,
            role='assistant', message=reply
        )

        return JsonResponse({'reply': reply})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(['POST'])
def api_recommend(request):
    """
    POST /api/recommend/
    Returns AI course recommendations based on posted profile.

    Request body (JSON):
        { "level": "beginner", "interests": ["python"], "goal": "get a job" }

    Response:
        { "recommendations": "1. Course name..." }
    """
    try:
        body    = json.loads(request.body)
        profile = {
            'level':     body.get('level', 'beginner'),
            'interests': body.get('interests', []),
            'goal':      body.get('goal', ''),
        }
        recommendations = get_ai_recommendation(profile)
        return JsonResponse({'recommendations': recommendations})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def api_analyze_course(request, pk):
    """
    GET /api/analyze/<id>/
    Runs full AI analysis on a course and saves results to DB.
    Call this after adding a new course with reviews.
    """
    course  = get_object_or_404(Course, pk=pk)
    results = analyze_course(course)

    # Save AI scores back to the course
    course.lis_score       = results['lis_score']
    course.fake_review_pct = results['fake_review_pct']
    course.sentiment_score = results['sentiment_score']
    course.save()

    return JsonResponse({
        'course':  course.title,
        'results': results,
    })