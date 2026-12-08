# Lee Kusowski
# ClassroomVMApp
# 12-06-2026

from django.db import models
from django.apps import apps
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Lab(models.Model):
    classroom = models.ForeignKey(apps.get_model("classroom", "Classroom", False),
                                   on_delete=models.CASCADE, related_name="labs", default=None)
    title = models.CharField(max_length=100)
    icon = models.CharField(max_length=50, default="bi-terminal", help_text="Refer to the Bootstrap Icons documentation for icons. Do not delete the 'bi-' prefix.")
    description = models.TextField(blank=True)
    vmid = models.PositiveIntegerField(help_text="Proxmox VM id this lab runs on")
    order = models.PositiveIntegerField(default=0)
    due_date = models.DateTimeField(null=True, blank=True)
    max_points = models.PositiveIntegerField(default=0)
    current_points = models.PositiveIntegerField(blank=True, default=0)
    max_attempts = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Maximum exercise attempts per student. Leave blank for unlimited attempts.",
    )

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Task(models.Model):
    lab = models.ForeignKey(Lab, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=200)
    instructions = models.TextField(help_text="HTML is allowed")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Question(models.Model):
    KIND_CHOICES = [("text", "Short answer"), ("textarea", "Long answer"), ("radio", "Multiple choice")]

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="questions")
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default="text")
    label = models.CharField(max_length=300, help_text="HTML is allowed")
    options = models.JSONField(default=list, blank=True, help_text='If Short or Long Answer, leave blank. If Multiple Choice, put your options in quotes separated by commas. Example: ["Option 1", "Option 2", "Option 3"]')
    correct_answer = models.TextField(help_text="If Multiple Choice, the correct option should be from the list above without quotes.")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.label

    def clean(self):
        super().clean()
        if self.kind == "radio" and self.correct_answer not in (self.options or []):
            raise ValidationError({
                "correct_answer": "The correct answer must be one of the listed options."
            })