from django.contrib import admin
from .models import Test, Question, Answer, UserResult
from django.utils.html import format_html


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 4
    min_num = 1


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    show_change_link = True

    fields = ['text', 'question_type', 'order']


@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = ['title', 'time_limit', 'question_count', 'description_short']
    search_fields = ['title', 'description']
    inlines = [QuestionInline]

    def question_count(self, obj):
        return obj.question_set.count()
    question_count.short_description = 'Вопросов'

    def description_short(self, obj):
        return obj.description[:100] + '...' if len(obj.description) > 100 else obj.description
    description_short.short_description = 'Описание'


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text_short', 'test', 'question_type', 'display_image', 'order']
    list_filter = ['test', 'question_type']       # <-- фильтр по тесту и типу
    search_fields = ['text']
    inlines = [AnswerInline]
    ordering = ['test', 'order']

    def display_image(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" />', obj.image.url)
        return "Нет изображения"
    display_image.short_description = "Изображение"

    def text_short(self, obj):
        return obj.text[:100] + '...' if len(obj.text) > 100 else obj.text
    text_short.short_description = 'Текст вопроса'


@admin.register(UserResult)
class UserResultAdmin(admin.ModelAdmin):
    list_display = ['user', 'test', 'score', 'max_score', 'percentage_display', 'completed_at']
    list_filter = ['test', 'completed_at']        # <-- фильтр по тесту и дате
    readonly_fields = ['completed_at']
    ordering = ['-completed_at']

    def percentage_display(self, obj):
        return f"{obj.percentage}%"
    percentage_display.short_description = 'Процент'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ['text', 'question', 'is_correct_display', 'test_name']
    list_filter = ['question__test', 'is_correct']  # <-- фильтр по тесту и правильности
    search_fields = ['text']

    def is_correct_display(self, obj):
        return '✓' if obj.is_correct else '✗'
    is_correct_display.short_description = 'Правильный'

    def test_name(self, obj):
        return obj.question.test.title
    test_name.short_description = 'Тест'