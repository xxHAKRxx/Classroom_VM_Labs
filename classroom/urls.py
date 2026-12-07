"""
Lee Kusowski
ClassroomVMApp
12-06-2026
"""

from django.urls import path
from django.views.generic import RedirectView

from .api_views import ExerciseAttemptCreateAPIView, TaskAnswerCheckAPIView
from .views import (
    ClassroomListView,
    ClassroomDetailExerciseListView,
    # SubmissionCreateExerciseDetailTaskListView
    )

urlpatterns = [
    path(
        "api/classroom/tasks/<int:pk>/check/",
        TaskAnswerCheckAPIView.as_view(),
        name="task_answer_check",
    ),
    path(
        "api/classroom/exercise-attempts/",
        ExerciseAttemptCreateAPIView.as_view(),
        name="exercise_attempt_create",
    ),
    path(
        "<int:pk>/<int:crn>/",
        ClassroomDetailExerciseListView.as_view(),
        name="classroom_detail_exercise_list",
        ),
    # path(
    #     "<int:pk>/attempt",
    #     SubmissionCreateExerciseDetailTaskListView.as_view(),
    #     name="submission_create_exercise_detail_task_list",
    # ),
    path("classrooms/", ClassroomListView.as_view(),
         name="classroom_list"),
    path('', RedirectView.as_view(pattern_name="classroom_list")),
]
