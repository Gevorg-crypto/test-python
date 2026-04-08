# Payment REST API

Асинхронное REST API приложение на базе **Sanic + SQLAlchemy + PostgreSQL**.

---

## Стек технологий

| Слой | Технология |
|---|---|
| Веб-фреймворк | [Sanic](https://sanic.dev/) 23.12 |
| ORM | SQLAlchemy 2.0 (async, asyncpg) |
| Миграции | Alembic (psycopg2) |
| База данных | PostgreSQL 16 |
| Аутентификация | JWT (PyJWT) |
| Хэширование паролей | bcrypt |
| Контейнеризация | Docker Compose |

---

## Учётные данные по умолчанию (созданы в миграции)

| Роль | Email | Пароль |
|---|---|---|
| **Пользователь** | `user@example.com` | `user1234` |
| **Администратор** | `admin@example.com` | `admin1234` |

---

## Запуск проекта

### Вариант 1 — Docker Compose (рекомендуется)

**Требования:** Docker Desktop / Docker Engine + Docker Compose v2

```bash
# 1. Клонировать репозиторий (или перейти в папку проекта)
cd /path/to/project

# 2. Собрать образы и запустить сервисы
docker compose up --build -d

# 3. Проверить статус
docker compose ps

# 4. Приложение доступно по адресу:
#    http://localhost:8000
```

> При первом запуске контейнер `app` автоматически выполняет `alembic upgrade head`,
> который создаёт таблицы и наполняет их тестовыми данными.

Остановка:
```bash
docker compose down          # остановить без удаления данных
docker compose down -v       # остановить и удалить volume с БД
```

---

### Вариант 2 — Локальный запуск без Docker

**Требования:** Python 3.11+, работающий PostgreSQL 15/16

#### 1. Создать виртуальное окружение и установить зависимости

```bash
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate.bat     # Windows

pip install -r requirements.txt
```

#### 2. Создать базу данных

```bash
# Если PostgreSQL запущен локально:
createdb payment_app
# или через psql:
# psql -U postgres -c "CREATE DATABASE payment_app;"
```

#### 3. Настроить переменные окружения

Создайте файл `.env` в корне проекта (или задайте переменные окружения вручную):

```dotenv
DB_HOST=localhost
DB_PORT=5432
DB_NAME=payment_app
DB_USER=postgres
DB_PASSWORD=postgres

JWT_SECRET=change-me-in-production-super-secret
PAYMENT_SECRET_KEY=gfdmhghif38yrf9ew0jkf32

APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=false
```

Загрузите `.env` перед запуском:
```bash
export $(grep -v '^#' .env | xargs)
```

#### 4. Применить миграции

```bash
alembic upgrade head
```

#### 5. Запустить приложение

```bash
python -m app.main
```

Приложение будет доступно по адресу `http://localhost:8000`.

---

## API Reference

### Аутентификация

| Метод | URL | Описание |
|---|---|---|
| `POST` | `/api/auth/login` | Вход для пользователя **и** администратора |

**Тело запроса:**
```json
{
  "email": "user@example.com",
  "password": "user1234"
}
```

**Ответ:**
```json
{
  "access_token": "<JWT>",
  "token_type": "Bearer",
  "user": { "id": 1, "email": "...", "full_name": "...", "is_admin": false }
}
```

Далее все защищённые запросы передают токен в заголовке:
```
Authorization: Bearer <JWT>
```

---

### Пользователь

| Метод | URL | Описание |
|---|---|---|
| `GET` | `/api/users/me` | Данные текущего пользователя |
| `GET` | `/api/users/me/accounts` | Список счетов с балансами |
| `GET` | `/api/users/me/payments` | Список платежей |

---

### Администратор

| Метод | URL | Описание |
|---|---|---|
| `GET` | `/api/admin/me` | Данные текущего администратора |
| `GET` | `/api/admin/users` | Список всех пользователей со счетами |
| `POST` | `/api/admin/users` | Создать пользователя |
| `PUT` | `/api/admin/users/<id>` | Обновить пользователя |
| `DELETE` | `/api/admin/users/<id>` | Удалить пользователя |

**Тело создания/обновления пользователя:**
```json
{
  "email": "new@example.com",
  "full_name": "New User",
  "password": "secure_password",
  "is_active": true
}
```

---

### Вебхук платёжной системы

| Метод | URL | Описание | Авторизация |
|---|---|---|---|
| `POST` | `/api/payments/webhook` | Зачислить платёж | нет |

**Тело запроса:**
```json
{
  "transaction_id": "5eae174f-7cd0-472c-bd36-35660f00132b",
  "user_id": 1,
  "account_id": 1,
  "amount": 100,
  "signature": "7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8"
}
```

**Формула подписи** (SHA256):
```
{account_id}{amount}{transaction_id}{user_id}{secret_key}
```

Пример (Python):
```python
import hashlib
secret = "gfdmhghif38yrf9ew0jkf32"
raw = f"1100{'5eae174f-7cd0-472c-bd36-35660f00132b'}1{secret}"
signature = hashlib.sha256(raw.encode()).hexdigest()
```

---

### Прочее

| Метод | URL | Описание |
|---|---|---|
| `GET` | `/health` | Health-check |

---

## Проверка подписи — пример

```python
import hashlib

def compute_signature(transaction_id, user_id, account_id, amount, secret_key):
    # amount: если целое - без дробной части
    amount_str = str(int(amount)) if float(amount) == int(float(amount)) else str(amount)
    raw = f"{account_id}{amount_str}{transaction_id}{user_id}{secret_key}"
    return hashlib.sha256(raw.encode()).hexdigest()

sig = compute_signature(
    transaction_id="5eae174f-7cd0-472c-bd36-35660f00132b",
    user_id=1,
    account_id=1,
    amount=100,
    secret_key="gfdmhghif38yrf9ew0jkf32",
)
print(sig)  # 7b47e41efe564a062029da3367bde8844bea0fb049f894687cee5d57f2858bc8
```
