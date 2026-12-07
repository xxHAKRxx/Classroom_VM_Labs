# Lee Kusowski
# ClassroomVMApp
# 12-06-2026

from django.contrib import admin

from .models import Classroom, ExerciseAttempt


# class TaskInLine(admin.StackedInline):
#     """Inlineof Tasks"""
#     model = Task 

# class ExerciseAdmin(admin.ModelAdmin):
#     """Admin View for Exercises"""
#     inlines = [
#         TaskInLine,
#     ]

# class ExerciseInLine(admin.StackedInline):
#     """Inline of Exercise"""
#     model = Exercise

class ClassroomAdmin(admin.ModelAdmin):
    '''Admin View for Classrooms'''
    readonly_fields = ("earned_points",)
    inlines = [
        
    ]


admin.site.register(Classroom, ClassroomAdmin)


@admin.register(ExerciseAttempt)
class ExerciseAttemptAdmin(admin.ModelAdmin):
    list_display = ("lab", "user", "earned_points", "max_points", "submitted_at")
    list_filter = ("lab", "submitted_at")
    readonly_fields = (
        "lab",
        "user",
        "answers",
        "results",
        "earned_points",
        "max_points",
        "submitted_at",
    )

    def has_add_permission(self, request):
        return False

# admin.site.register(Exercise, ExerciseAdmin)
# admin.site.register(Task)
