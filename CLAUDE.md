# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Telegram-бот (`measureBot`) для учёта силовых тренировок: пользователь настраивает план (дни → упражнения), записывает подходы (вес × повторения), а по завершении тренировки бот считает суммарный тоннаж и сравнивает его с прошлой тренировкой того же дня, показывая прогресс.

## Commands

Зависимости и запуск (Windows, venv лежит в `.venv/`):

```bash
# установка зависимостей
.venv/Scripts/python.exe -m pip install -r requirements.txt

# запуск бота (long polling)
.venv/Scripts/python.exe main.py

# быстрая проверка синтаксиса после правок
.venv/Scripts/python.exe -m py_compile app/database/requests.py app/handlers/training_plan_start.py app/handlers/start.py
```

Автоматических тестов и линтера в проекте нет.

## Configuration

Конфиг читается из `.env` (см. `app/config.py`), файл в git не коммитится:
- `API_TOKEN` — токен бота от BotFather.
- `DATABASE_URL` — строка подключения для async SQLAlchemy, формат `postgresql+asyncpg://user:pass@host/db` (используется драйвер `asyncpg`).

## Architecture

Стек: **aiogram 3.x** (Telegram), **SQLAlchemy 2.0 async** + **asyncpg** (PostgreSQL).

Точка входа `main.py`: создаёт таблицы, поднимает `Dispatcher` с `MemoryStorage`, подключает два роутера и запускает `start_polling`.

Слои:
- `app/handlers/` — хендлеры aiogram (вся логика диалога и переходов). `start.py` — `/start` и онбординг; `training_plan_start.py` — основной файл со всем остальным (настройка плана, запись тренировки, просмотр/редактирование записей).
- `app/database/requests.py` — **единственный** слой доступа к БД: все запросы обёрнуты в `async with async_session()`. Хендлеры не работают с ORM напрямую, только через функции отсюда.
- `app/database/models.py` — ORM-модели; `connection.py` — движок и `async_session`.
- `app/keyboards.py` — все клавиатуры (Reply и Inline), включая фабрики кнопок по данным (`get_days_selection_buttons`, `get_sets_keyboard` и т.п.).
- `app/utils/training_plan.py` — переиспользуемые помощники: общие функции показа (`show_days`, `show_exercises`, `show_training_records_dates`) и сборка/рендер записи тренировки (`build_training_state`, `render_training_text`).
- `app/state.py` — одна `StatesGroup` (`SettingsTrainingPlan`) на все сценарии.

### Ключевая идея: FSM + поле `action`

Состояние диалога хранится в aiogram FSM (`MemoryStorage` — **сбрасывается при перезапуске бота**). Главный приём, без понимания которого код читается тяжело:

- В FSM-данные кладётся ключ **`action`** (`add_day`, `edit_day`, `start_training`, `training_records`, `add_exercise`, `edit_exercises`, `edit_training_records`). Он определяет «в каком сценарии мы находимся».
- Общие хендлеры и функции (`show_days`, `show_exercises`, `callback_select_day`, `callback_select_exercise`) **ветвятся по `action`**, переиспользуя один и тот же UI для разных сценариев. Меняя поведение выбора дня/упражнения, ищи нужную ветку `if action == ...`.
- Inline-кнопки выбора сущностей используют callback_data вида `select_day:<id>`, `select_exercise:<id>`, `select_training_session:<id>`, `select_set:<id>` и разбираются хендлерами с `F.data.startswith(...)`; кнопки внутри конкретного шага — через `StateFilter`.

### Модель данных

`User` → `Day_name` (тренировочный день) → `Exercise` (упражнение в дне). Запись тренировки:
- `TrainingSession` — одна тренировка (есть `is_active`/`finished_at`); активная переиспользуется в рамках одного дня.
- `Training` — одна строка = один **подход**: `weight`, `reps`, `set_number` (нумеруется в пределах упражнения внутри сессии), ссылки на `exercise_id`/`session_id`.
- `TrainingResult` — итоговый `total_weight` (тоннаж = Σ `weight*reps`) на сессию; используется для сравнения с прошлой тренировкой того же дня.

### Сквозные соглашения

- **Soft delete везде**: вместо удаления проставляется `deleted_at`. Любой SELECT должен фильтровать `deleted_at.is_(None)`; «удаление» — это `UPDATE ... SET deleted_at`.
- Схема БД создаётся автоматически при старте (`create_table()` → `Base.metadata.create_all`). **Миграций нет** — изменение моделей не применяется к существующим таблицам автоматически.
- Тексты сообщений в HTML parse mode (задан глобально в `main.py`).
- **Валидация числового ввода** (вес/повторения) единообразна в трёх местах — `input_weight`, `input_reps` и редактирование подхода `edit_set_values`. Правила: вес — `float` с поддержкой запятой (`.replace(",", ".")`), повторения — `int`; оба должны быть `> 0`. При нарушении хендлер отвечает текстовой ошибкой и делает `return` (без смены состояния). Любую новую точку ввода чисел приводи к этим же правилам.

## Deployment

Прод крутится в Docker на отдельном сервере (без compose, через ручной `docker run`):
- Бот — контейнер `tg-bot-container` из образа `measure-bot` (`Dockerfile` в корне). `.env` запекается в образ через `COPY . .`, поэтому `--env-file` при запуске не нужен.
- БД — отдельный контейнер `bot-postgres-db` (postgres:16-alpine), живёт постоянно; бот ходит в неё по имени.
- Оба контейнера в одной docker-сети `bot-network` (по ней работает DNS по имени контейнера) с политикой `--restart unless-stopped`.

Выкатка изменений: `git pull` на сервере → пересборка и пересоздание контейнера бота:
```bash
docker build -t measure-bot .
docker rm -f tg-bot-container
docker run -d --name tg-bot-container --network bot-network --restart unless-stopped measure-bot
```
Пересборка (`build`) обязательна — без неё в контейнере останется старый код. БД при этом не трогается, история сохраняется.
