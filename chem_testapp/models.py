from django.db import models
from django.contrib.auth.models import User

class Test(models.Model):
    title = models.CharField(max_length=50, verbose_name="Название теста")
    description = models.TextField(verbose_name="Описание")
    time_limit = models.PositiveIntegerField(default=30, help_text="В минутах", verbose_name="Лимит времени")

    def __str__(self):
        return self.title

    def calculate_max_score(self):
        return self.question_set.count()


class Question(models.Model):
    TEST_TYPES = [
        ('single', 'Один ответ'),
        ('multiple', 'Несколько ответов'),
        ('input', 'Ввод ответа'),
    ]

    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    text = models.TextField()
    image = models.ImageField(upload_to='questions/', null=True, blank=True)
    question_type = models.CharField(max_length=10, choices=TEST_TYPES)
    order = models.IntegerField(default=0)

    def __str__(self):
        return self.text[:100]


class Answer(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.text} {'✓' if self.is_correct else '✗'}"


class UserResult(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    test = models.ForeignKey(Test, on_delete=models.CASCADE)
    score = models.IntegerField()
    max_score = models.IntegerField()
    completed_at = models.DateTimeField(auto_now_add=True)
    completion_time = models.IntegerField(default=0, verbose_name="Время выполнения (сек)")

    def __str__(self):
        return f"{self.user.username} - {self.test.title} - {self.score}/{self.max_score}"

    @property
    def percentage(self):
        if self.max_score == 0:
            return 0
        return round((self.score / self.max_score) * 100, 1)

    class Meta:
        ordering = ['-completed_at']