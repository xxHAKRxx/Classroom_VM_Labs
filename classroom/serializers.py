from rest_framework import serializers

from labs.models import Lab

from .models import ExerciseAttempt


class TaskAnswerCheckSerializer(serializers.Serializer):
    answers = serializers.DictField(
        child=serializers.CharField(allow_blank=True, trim_whitespace=False),
    )


class ExerciseAttemptSerializer(serializers.ModelSerializer):
    lab_id = serializers.PrimaryKeyRelatedField(
        source="lab",
        queryset=Lab.objects.all(),
    )
    answers = serializers.DictField(
        child=serializers.DictField(
            child=serializers.CharField(allow_blank=True, trim_whitespace=False),
        ),
    )

    class Meta:
        model = ExerciseAttempt
        fields = ("id", "lab_id", "answers", "submitted_at")
        read_only_fields = ("id", "submitted_at")

    def validate(self, attrs):
        lab = attrs["lab"]
        answers = attrs["answers"]
        tasks = list(lab.tasks.prefetch_related("questions"))
        task_ids = {task.pk for task in tasks}
        invalid_task_keys = [
            task_id
            for task_id in answers
            if not task_id.isdigit() or str(int(task_id)) != task_id
        ]

        if not tasks:
            raise serializers.ValidationError({
                "lab_id": "This exercise has no tasks to submit."
            })
        submitted_task_ids = {int(task_id) for task_id in answers if task_id.isdigit()}
        if invalid_task_keys or submitted_task_ids != task_ids:
            raise serializers.ValidationError({
                "answers": "Submit answers for every task in this exercise."
            })

        normalized_answers = {}
        for task in tasks:
            task_answers = answers[str(task.pk)]
            question_ids = {question.pk for question in task.questions.all()}
            expected_answer_keys = {f"q{question_id}" for question_id in question_ids}
            invalid_answers = [
                key
                for key in task_answers
                if key not in expected_answer_keys
            ]
            if invalid_answers:
                raise serializers.ValidationError({
                    "answers": "Answers must refer to questions belonging to their task."
                })

            normalized_answers[str(task.pk)] = {
                str(question_id): task_answers.get(f"q{question_id}", "")
                for question_id in sorted(question_ids)
            }

        attrs["answers"] = normalized_answers
        return attrs
