# Lee Kusowski
# AI Assisted
# ClassroomVMApp
# 12-06-2026

from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.urls import reverse
from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from labs.models import Lab, Question, Task

from .models import ExerciseAttempt, best_attempt_points_by_classroom
from .serializers import ExerciseAttemptSerializer, TaskAnswerCheckSerializer


def answer_is_correct(submitted, correct_answer):
    correct_answer = correct_answer.strip()
    return bool(correct_answer) and submitted.strip() == correct_answer


def grade_exercise(lab, answers):
    """Compare every submitted answer with its instructor-provided answer."""
    questions = list(
        Question.objects.filter(task__lab=lab)
        .order_by("task__order", "task_id", "order", "id")
    )
    results = {}
    correct_count = 0

    for question in questions:
        submitted = answers[str(question.task_id)].get(str(question.pk), "")
        is_correct = answer_is_correct(submitted, question.correct_answer)
        results.setdefault(str(question.task_id), {})[str(question.pk)] = is_correct
        correct_count += is_correct

    earned_points = Decimal("0.00")
    if questions:
        earned_points = (
            Decimal(lab.max_points) * correct_count / len(questions)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    return results, earned_points


class TaskAnswerCheckAPIView(generics.GenericAPIView):
    """Check a task's answers without creating an exercise attempt."""

    serializer_class = TaskAnswerCheckSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task = get_object_or_404(
            Task.objects.prefetch_related("questions"),
            pk=kwargs["pk"],
        )
        answers = serializer.validated_data["answers"]
        question_keys = {f"q{question.pk}" for question in task.questions.all()}
        if not set(answers).issubset(question_keys):
            raise serializers.ValidationError({
                "answers": "Answers must refer to questions belonging to this task."
            })

        results = {
            str(question.pk): answer_is_correct(
                answers.get(f"q{question.pk}", ""),
                question.correct_answer,
            )
            for question in task.questions.all()
        }
        return Response(
            {
                "task_id": task.pk,
                "is_correct": all(results.values()),
                "results": results,
            },
            status=status.HTTP_200_OK,
        )


class ExerciseAttemptCreateAPIView(generics.GenericAPIView):
    """Save a student's answers for a complete lab exercise attempt."""

    serializer_class = ExerciseAttemptSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lab_id = serializer.validated_data["lab"].pk

        with transaction.atomic():
            lab = Lab.objects.select_for_update().get(pk=lab_id)
            attempts_used = ExerciseAttempt.objects.filter(
                lab=lab,
                user=request.user,
            ).count()

            if lab.max_attempts is not None and attempts_used >= lab.max_attempts:
                raise serializers.ValidationError({
                    "detail": "You have reached the attempt limit for this exercise."
                })

            results, earned_points = grade_exercise(
                lab,
                serializer.validated_data["answers"],
            )
            attempt = serializer.save(
                lab=lab,
                user=request.user,
                results=results,
                earned_points=earned_points,
                max_points=lab.max_points,
            )
            attempts_used += 1

        attempts_remaining = (
            None
            if lab.max_attempts is None
            else lab.max_attempts - attempts_used
        )
        classroom = lab.classroom
        classroom_earned_points = best_attempt_points_by_classroom(
            request.user,
        ).get(classroom.pk, Decimal("0.00"))
        classroom_score = classroom.score_for(classroom_earned_points)
        return Response(
            {
                "id": attempt.pk,
                "lab_id": lab.pk,
                "attempts_used": attempts_used,
                "attempts_remaining": attempts_remaining,
                "earned_points": str(attempt.earned_points),
                "max_points": attempt.max_points,
                "score": (
                    None
                    if attempt.score is None
                    else str(attempt.score)
                ),
                "classroom_earned_points": str(classroom_earned_points),
                "classroom_max_points": classroom.max_points,
                "classroom_score": (
                    None if classroom_score is None else str(classroom_score)
                ),
                "redirect_url": reverse(
                    "classroom_detail_exercise_list",
                    kwargs={"pk": classroom.pk, "crn": classroom.crn},
                ),
                "results": attempt.results,
            },
            status=status.HTTP_201_CREATED,
        )
