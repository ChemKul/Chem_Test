from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from .models import Test, Question, Answer, UserResult
import json
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .forms import SimpleUserCreationForm
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
import csv
import random

def calculate_score_from_answers(test, answers_dict):
    score = 0
    questions = test.question_set.all()
    for question in questions:
        qid = str(question.id)
        user_answer = answers_dict.get(qid)

        if question.question_type == 'input':
            correct = question.answer_set.filter(is_correct=True).first()
            if correct and isinstance(user_answer, str):
                if user_answer.strip().lower() == correct.text.strip().lower():
                    score += 1
        elif question.question_type == 'single':
            correct_ids = list(question.answer_set.filter(is_correct=True).values_list('id', flat=True))
            if isinstance(user_answer, list) and len(user_answer) == 1:
                if int(user_answer[0]) in correct_ids:
                    score += 1
        elif question.question_type == 'multiple':
            correct_ids = set(question.answer_set.filter(is_correct=True).values_list('id', flat=True))
            if isinstance(user_answer, list):
                user_ids = set(int(x) for x in user_answer)
                if user_ids == correct_ids:
                    score += 1
    return score
def home(request):
    tests_list = Test.objects.all()
    paginator = Paginator(tests_list, 5)
    page_number = request.GET.get('page')

    try:
        tests = paginator.page(page_number)
    except PageNotAnInteger:
        tests = paginator.page(1)
    except EmptyPage:
        tests = paginator.page(paginator.num_pages)

    return render(request, 'home.html', {'tests': tests})

@login_required
def test_detail(request, test_id):
    test = get_object_or_404(Test, pk=test_id)
    # Получаем все вопросы и перемешиваем
    questions = list(test.question_set.all())
    random.shuffle(questions)

    # Для каждого вопроса получаем ответы и перемешиваем
    questions_data = []
    for question in questions:
        answers = list(question.answer_set.all())
        random.shuffle(answers)
        questions_data.append({
            'question': question,
            'answers': answers
        })

    return render(request, 'test.html', {
        'test': test,
        'questions_data': questions_data,
        'time_limit': test.time_limit * 60
    })

def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = SimpleUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            return redirect('home')
    else:
        form = SimpleUserCreationForm()
    return render(request, 'registration/register.html',
                  {'form': form})

def user_login(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect('home')
    else:
        form = AuthenticationForm()
    return render(request, 'registration/login.html',{
        'form': form
    })

def user_logout(request):
    logout(request)
    return redirect('home')


@login_required
def user_profile(request):
    results_list = UserResult.objects.filter(user=request.user).select_related('test').order_by('-completed_at')
    paginator = Paginator(results_list, 10)
    page_number = request.GET.get('page')
    try:
        results = paginator.page(page_number)
    except PageNotAnInteger:
        results = paginator.page(1)
    except EmptyPage:
        results = paginator.page(paginator.num_pages)


    percentages = [r.percentage for r in results_list]
    avg_percentage = sum(percentages) / len(percentages) if percentages else 0
    best_percentage = max(percentages) if percentages else 0

    return render(request, 'results.html', {
        'results': results,
        'avg_percentage': avg_percentage,
        'best_percentage': best_percentage,
    })

@login_required
@csrf_exempt
def save_result(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            test_id = data['test_id']
            answers = data.get('answers', {})
            time_spent = data.get('time_spent', 0)

            test = Test.objects.get(pk=test_id)
            max_score = test.calculate_max_score()
            score = calculate_score_from_answers(test, answers)

            UserResult.objects.create(
                user=request.user,
                test=test,
                score=score,
                max_score=max_score,
                completion_time=time_spent
            )

            return JsonResponse({
                'success': True,
                'score': score,
                'max_score': max_score
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Invalid method'})


@login_required
def export_results_csv(request):

    results = UserResult.objects.filter(user=request.user).select_related('test').order_by('-completed_at')


    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response ['Content-Disposition'] = 'attachment; filename="my_results.csv"'

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Тест', 'Баллы', 'Макс. балл', 'Процент', 'Дата', 'Время (сек)'])

    for r in results:
        writer.writerow([
            r.test.title,
            r.score,
            r.max_score,
            f"{r.percentage}%",
            r.completed_at.strftime('%d.%m.%Y %H:%M'),
            r.completion_time
        ])

    return response