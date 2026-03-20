# app/urls.py
# All URL routes for DoubtGenius AI
# Each path() connects a URL to a view function

from django.urls import path
from . import views

urlpatterns = [

    # ── Main Pages ────────────────────────────────────
    path('',
         views.landing,
         name='landing'),                  # http://127.0.0.1:8000/

    path('dashboard/',
         views.dashboard,
         name='dashboard'),               # http://127.0.0.1:8000/dashboard/

    path('courses/',
         views.course_list,
         name='course_list'),             # http://127.0.0.1:8000/courses/

    path('courses/<int:pk>/',
         views.course_detail,
         name='course_detail'),           # http://127.0.0.1:8000/courses/1/

    path('compare/',
         views.compare,
         name='compare'),                 # http://127.0.0.1:8000/compare/

    path('analytics/',
         views.analytics,
         name='analytics'),               # http://127.0.0.1:8000/analytics/

    path('chat/',
         views.tutor_chat,
         name='tutor_chat'),              # http://127.0.0.1:8000/chat/

    path('profile/',
         views.profile,
         name='profile'),                 # http://127.0.0.1:8000/profile/

    # ── Auth Pages ────────────────────────────────────
    path('login/',
         views.login_view,
         name='login'),                   # http://127.0.0.1:8000/login/

    path('logout/',
         views.logout_view,
         name='logout'),                  # http://127.0.0.1:8000/logout/

    path('register/',
         views.register_view,
         name='register'),                # http://127.0.0.1:8000/register/

    # ── JSON API Endpoints (called by JS fetch) ───────
    path('api/courses/',
         views.api_courses,
         name='api_courses'),             # returns JSON list of courses

    path('api/courses/<int:pk>/',
         views.api_course_detail,
         name='api_course_detail'),       # returns JSON for one course

    path('api/chat/',
         views.api_chat,
         name='api_chat'),                # AI tutor chat endpoint

    path('api/recommend/',
         views.api_recommend,
         name='api_recommend'),           # AI recommendations endpoint

    path('api/analyze/<int:pk>/',
         views.api_analyze_course,
         name='api_analyze_course'),      # run AI analysis on a course
]