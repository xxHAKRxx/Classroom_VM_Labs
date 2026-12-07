"""
Lee Kusowski
ClassroomVMApp
12-06-2026
"""

from decimal import Decimal
from decimal import ROUND_HALF_UP

from django.db import models
from django.conf import settings
from django.utils.functional import cached_property

class Classroom(models.Model):
    '''Model for Classroom'''

    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name = "classrooms",
        on_delete = models.CASCADE,
    )

    class_name = models.CharField(max_length=50)
    crn = models.IntegerField(blank=True)
    description = models.TextField(blank=True)
    earned_points = models.IntegerField(blank=True, default=0)
    created = models.DateTimeField(auto_now_add = True)
    updated = models.DateTimeField(auto_now = True)

    @cached_property
    def max_points(self):
        """Return the sum of the maximum points for this classroom's Labs."""
        return self.labs.aggregate(total=models.Sum("max_points"))["total"] or 0

    @property
    def score(self):
        """Return the earned points as a percentage of maximum points."""
        return self.score_for(self.earned_points or 0)

    def score_for(self, earned_points):
        if not self.max_points:
            return None
        percentage = Decimal(earned_points) * 100 / Decimal(self.max_points)
        return percentage.quantize(Decimal("0.01"))

    def __str__(self):
        '''Set string to return when refering to an instance'''

        return str(self.class_name)


class ExerciseAttempt(models.Model):
    """A student's submitted answers for an entire lab exercise."""

    lab = models.ForeignKey(
        "labs.Lab",
        related_name="exercise_attempts",
        on_delete=models.CASCADE,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="exercise_attempts",
        on_delete=models.CASCADE,
    )
    answers = models.JSONField(default=dict)
    results = models.JSONField(default=dict, editable=False)
    earned_points = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
    )
    max_points = models.PositiveIntegerField(default=0, editable=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("submitted_at", "id")

    def __str__(self):
        return f"{self.user} - {self.lab} (attempt {self.pk})"

    @property
    def score(self):
        if not self.max_points:
            return None
        percentage = self.earned_points * 100 / Decimal(self.max_points)
        return percentage.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def best_attempt_points_by_classroom(user):
    """Return each classroom's total points from this user's best Lab attempts."""
    best_attempts = (
        ExerciseAttempt.objects.filter(user=user)
        .order_by()
        .values("lab__classroom_id", "lab_id")
        .annotate(best_points=models.Max("earned_points"))
    )
    totals = {}
    for attempt in best_attempts:
        classroom_id = attempt["lab__classroom_id"]
        totals[classroom_id] = (
            totals.get(classroom_id, Decimal("0.00")) + attempt["best_points"]
        )
    return totals


def best_attempts_by_lab(user, classroom):
    """Return this user's highest-point attempt for each Lab in a classroom."""
    attempts = (
        ExerciseAttempt.objects.filter(user=user, lab__classroom=classroom)
        .order_by("lab_id", "-earned_points", "-submitted_at", "-id")
    )
    best_attempts = {}
    for attempt in attempts:
        best_attempts.setdefault(attempt.lab_id, attempt)
    return best_attempts


## NOW IN LABS REPO
# class Exercise(models.Model):
#     '''Model for Exercise'''

#     classroom = models.ForeignKey(
#         Classroom,
#         related_name = "exercises",
#         on_delete=models.CASCADE,
#         )

#     exercise_name = models.CharField(max_length=50)
#     vm_url = models.URLField(blank=False)
#     description = models.TextField(blank=True)
#     max_points = models.IntegerField()
#     due_date = models.DateTimeField(auto_now = True, blank = True)
#     created = models.DateTimeField(auto_now_add = True)
#     updated = models.DateTimeField(auto_now = True)

#     def __str__(self):
#         '''Set string to return when refering to an instance'''

#         return str(self.exercise_name)

# class Task(models.Model):
#     '''Model for Task'''

#     exercise = models.ForeignKey(
#         Exercise,
#         related_name = "tasks",
#         on_delete = models.CASCADE,
#     )
#     task_name = models.CharField(max_length=50)
#     description = models.TextField(blank=True)
#     max_points = models.IntegerField()
#     flag = models.TextField()
#     created = models.DateTimeField()
#     updated = models.DateTimeField(auto_now = True)

#     def __str__(self):
#         '''Set string to return when refering to an instance'''

#         return str(self.task_name)

# class Submission(models.Model):
#     '''Model for Submission'''

#     exercise = models.ForeignKey(
#         Exercise,
#         related_name = "exercise_submission",
#         on_delete = models.CASCADE,
#     )

#     user = models.ForeignKey(
#         settings.AUTH_USER_MODEL,
#         related_name = "submissions",
#         on_delete = models.CASCADE,
#     )

#     earned_points = models.IntegerField(blank=True)
#     input_flag = models.TextField(blank=True, max_length=50)
#     attempted_time = models.DateTimeField(auto_now_add = True)
#     submitted_time = models.DateTimeField(auto_now_add = True)
#     is_submitted = models.BooleanField(default=False)


#     class Meta:
#         ordering = ("submitted_time",)
