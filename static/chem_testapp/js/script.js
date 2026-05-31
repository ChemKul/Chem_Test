// таймер при обновлении
const timerElement = document.getElementById('time');
let totalTime = parseInt(timerElement.textContent);
let timeLeft;
let startTimestamp;

const storageKey = `testTimer_${window.testConfig.testId}`;
const savedTimer = JSON.parse(sessionStorage.getItem(storageKey));

if (savedTimer && savedTimer.testId === window.testConfig.testId) {
    const elapsed = Math.floor((Date.now() - savedTimer.startTimestamp) / 1000);
    timeLeft = Math.max(savedTimer.remaining - elapsed, 0);
    startTimestamp = savedTimer.startTimestamp;
    if (timeLeft <= 0) {
        document.getElementById('test-form').requestSubmit();
    }
} else {

    timeLeft = totalTime;
    startTimestamp = Date.now();
    sessionStorage.setItem(storageKey, JSON.stringify({
        testId: window.testConfig.testId,
        totalTime: totalTime,
        startTimestamp: startTimestamp,
        remaining: timeLeft
    }));
}

// таймер
const timerContainer = document.getElementById('timer-container');

function updateTimer() {
    const minutes = Math.floor(timeLeft / 60);
    const seconds = timeLeft % 60;
    timerElement.textContent = `${minutes}:${seconds.toString().padStart(2, '0')}`;

    timerContainer.classList.remove('bg-warning', 'bg-danger', 'text-dark');
    if (timeLeft <= 60) {
        timerContainer.classList.add('bg-danger');
    } else if (timeLeft <= 300) {
        timerContainer.classList.add('bg-warning', 'text-dark');
    }
}

const timerInterval = setInterval(() => {
    timeLeft--;
    const currentData = JSON.parse(sessionStorage.getItem(storageKey));
    if (currentData) {
        currentData.remaining = timeLeft;
        sessionStorage.setItem(storageKey, JSON.stringify(currentData));
    }
    updateTimer();
    if (timeLeft <= 0) {
        clearInterval(timerInterval);
        sessionStorage.removeItem(storageKey);
        document.getElementById('test-form').requestSubmit();
    }
}, 1000);

updateTimer();

// подсчет баллов
function calculateScoreAndHighlight() {
    let score = 0;
    const questions = document.querySelectorAll('.question');

    questions.forEach(question => {
        const type = question.dataset.type;

        if (type === 'single') {
            const selected = question.querySelector('input[type="radio"]:checked');
            question.querySelectorAll('.form-check').forEach(div => {
                const radio = div.querySelector('input');
                if (radio.dataset.correct === 'true') {
                    div.classList.add('text-success', 'fw-bold');
                }
                radio.disabled = true;
            });

            if (selected && selected.dataset.correct === 'true') {
                score++;
                question.classList.add('border-success');
            } else {
                question.classList.add('border-danger');
                if (selected && selected.dataset.correct === 'false') {
                    selected.parentElement.classList.add('text-danger');
                }
            }

        } else if (type === 'multiple') {
            const checkboxes = question.querySelectorAll('input[type="checkbox"]');
            let allCorrect = true;
            checkboxes.forEach(cb => {
                const isCorrect = cb.dataset.correct === 'true';
                if (isCorrect && !cb.checked) allCorrect = false;
                if (!isCorrect && cb.checked) allCorrect = false;
                cb.disabled = true;
                if (isCorrect) {
                    cb.parentElement.classList.add('text-success', 'fw-bold');
                }
            });
            if (allCorrect) {
                score++;
                question.classList.add('border-success');
            } else {
                question.classList.add('border-danger');
            }

        } else if (type === 'input') {
            const input = question.querySelector('input[type="text"]');
            const correctAnswer = input.dataset.correctAnswer.trim().toLowerCase();
            const userAnswer = input.value.trim().toLowerCase();
            if (userAnswer === correctAnswer) {
                score++;
                question.classList.add('border-success');
                input.classList.add('is-valid');
            } else {
                question.classList.add('border-danger');
                input.classList.add('is-invalid');
                const hint = document.createElement('small');
                hint.className = 'text-success ms-2';
                hint.textContent = `Правильный ответ: ${input.dataset.correctAnswer}`;
                input.parentNode.appendChild(hint);
            }
            input.disabled = true;
        }
    });

    return score;
}

// сбор ответов
function collectAnswers() {
    const answers = {};
    const questions = document.querySelectorAll('.question');
    questions.forEach(question => {
        const qid = question.dataset.id;
        const type = question.dataset.type;

        if (type === 'single') {
            const selected = question.querySelector('input[type="radio"]:checked');
            answers[qid] = selected ? [selected.value] : [];
        } else if (type === 'multiple') {
            const checked = question.querySelectorAll('input[type="checkbox"]:checked');
            answers[qid] = Array.from(checked).map(cb => cb.value);
        } else if (type === 'input') {
            const input = question.querySelector('input[type="text"]');
            answers[qid] = input.value.trim();
        }
    });
    return answers;
}

// отправка результата на сервер
async function sendResult(score, answers) {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    const timeSpent = totalTime - timeLeft;

    try {
        const response = await fetch(window.testConfig.saveResultUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken,
            },
            body: JSON.stringify({
                test_id: window.testConfig.testId,
                answers: answers,
                time_spent: timeSpent
            })
        });
        const data = await response.json();
        if (data.success) {
            return data;
        } else {
            console.error('Ошибка сохранения:', data.error);
            return null;
        }
    } catch (e) {
        console.error('Сетевая ошибка:', e);
        return null;
    }
}

// результаты
function displayResults(score, maxScore, serverScore) {
    const finalScore = serverScore !== undefined ? serverScore : score;
    const percentage = Math.round((finalScore / maxScore) * 100);
    const timeSpent = totalTime - timeLeft;
    const min = Math.floor(timeSpent / 60);
    const sec = timeSpent % 60;

    let alertClass = 'alert-success';
    if (percentage < 50) alertClass = 'alert-danger';
    else if (percentage < 80) alertClass = 'alert-warning';

    const resultHtml = `
        <div class="alert ${alertClass} mt-4">
            <h3>Тест завершён!</h3>
            <p>Ваш результат: <strong>${finalScore} из ${maxScore}</strong> (${percentage}%)</p>
            <p>Затраченное время: ${min} мин ${sec} сек</p>
        </div>
        <div class="d-grid gap-2 d-md-flex">
            <a href="${window.testConfig.homeUrl}" class="btn btn-primary me-2">Вернуться к тестам</a>
            <a href="${window.testConfig.profileUrl}" class="btn btn-secondary">Профиль</a>
        </div>
    `;

    document.getElementById('result-container').innerHTML = resultHtml;
    document.getElementById('result-container').style.display = 'block';
    document.getElementById('test-form').style.display = 'none';
    document.getElementById('timer-container').style.display = 'none';

    if (percentage === 100) {
        startFireworks();
    }
}

// салют
function startFireworks() {
    const canvas = document.createElement('canvas');
    canvas.style.position = 'fixed';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100%';
    canvas.style.height = '100%';
    canvas.style.pointerEvents = 'none';
    canvas.style.zIndex = '9999';
    document.body.appendChild(canvas);

    const ctx = canvas.getContext('2d');
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;

    const particles = [];
    const colors = ['#ff0', '#f00', '#0f0', '#00f', '#f0f', '#0ff', '#ffa500', '#ff69b4'];

    for (let burst = 0; burst < 5; burst++) {
        setTimeout(() => {
            const burstX = Math.random() * canvas.width;
            const burstY = canvas.height * 0.3 + Math.random() * canvas.height * 0.4;
            for (let i = 0; i < 40; i++) {
                const angle = Math.random() * Math.PI * 2;
                const speed = 2 + Math.random() * 6;
                particles.push({
                    x: burstX,
                    y: burstY,
                    vx: Math.cos(angle) * speed,
                    vy: Math.sin(angle) * speed,
                    life: 1.0,
                    color: colors[Math.floor(Math.random() * colors.length)],
                    size: 2 + Math.random() * 4
                });
            }
        }, burst * 400);
    }

    function animate() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        for (let i = particles.length - 1; i >= 0; i--) {
            const p = particles[i];
            p.x += p.vx;
            p.y += p.vy;
            p.vy += 0.05;
            p.life -= 0.015;
            if (p.life <= 0) {
                particles.splice(i, 1);
                continue;
            }
            ctx.globalAlpha = p.life;
            ctx.fillStyle = p.color;
            ctx.beginPath();
            ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
            ctx.fill();
        }
        ctx.globalAlpha = 1;

        if (particles.length > 0) {
            requestAnimationFrame(animate);
        } else {
            canvas.remove();
        }
    }

    setTimeout(animate, 200);
}

// обработчик отправки
document.getElementById('test-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    clearInterval(timerInterval);
    sessionStorage.removeItem(storageKey);  // очищаем сохранённый таймер

    const clientScore = calculateScoreAndHighlight();
    const answers = collectAnswers();

    const serverResponse = await sendResult(clientScore, answers);

    let finalScore = clientScore;
    let maxScore = window.testConfig.maxScore;

    if (serverResponse && serverResponse.success) {
        finalScore = serverResponse.score;
        maxScore = serverResponse.max_score;
    }

    displayResults(clientScore, maxScore, finalScore);
});