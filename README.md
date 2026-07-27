# Сервис backend для лендинга

Простой backend-сервис для контактной формы разработчика с API, AI-анализом и документацией.
Django + Django REST Framework + OpenAI + drf-spectacular.

## Что реализовано

- `POST /api/contact` — прием и валидация формы обратной связи
- `GET /api/schema` — OpenAPI документация
- AI-анализ текста комментария через OpenAI
- Фоллбек на локальный анализ, если AI недоступен
- Отправка email-уведомлений владельцу и копии пользователю
- Логирование запросов в `runtime/app.log`
- Файловый rate limiting в `runtime/rate_limit.json`

## Установка

```bash
python3 -m venv venv
source venv/bin/activate
python3 -m pip install -r requirements.txt
cp .env.example .env
python3 manage.py migrate
python3 manage.py runserver 8000
```

## Переменные окружения

Настройка через `.env`:

- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_SECRET_KEY`
- `DEFAULT_FROM_EMAIL`
- `SITE_OWNER_EMAIL`
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`
- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `RATE_LIMIT_REQUESTS`
- `RATE_LIMIT_WINDOW_SECONDS`
- `CORS_ALLOW_ALL_ORIGINS`

## API

### POST /api/contact

Тело запроса:

```json
{
  "name": "Алексей",
  "email": "alex@example.com",
  "phone": "+79161234567",
  "comment": "Хочу обсудить проект для сотрудничества."
}
```

Успешный ответ:

```json
{
  "detail": "Message received successfully.",
  "sentiment": "neutral",
  "category": "other",
  "suggested_reply": "Thank you for your message. I have received your request and will respond as soon as possible."
}
```

Ошибки:

- `400` — ошибка валидации
- `429` — превышен лимит запросов
- `500` — внутренняя ошибка сервиса

### GET /api/schema

Возвращает OpenAPI-схему API.

## AI-интеграция

Сервис отправляет текст комментария в OpenAI для анализа тональности, классификации запроса и генерации ответа. Если OpenAI не доступен, используется локальная ключевая логика.

## Хранение данных

- `runtime/app.log` — лог запросов и ошибок
- `runtime/rate_limit.json` — состояние rate limiting
- `runtime/sent_emails/` — файлы писем при отсутствии SMTP
