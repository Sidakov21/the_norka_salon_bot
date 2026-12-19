# 🌸 Telegram-бот салона красоты «The Norka»

Асинхронный Telegram-бот на Python, `aiogram 3.x` и SQLite (`aiosqlite`). Рекомендуемый способ размещения — **Amvera Cloud (PaaS)**. Инструкция для **VPS** также сохранена.

## Возможности

1. **Уход и стрижка:** описания услуг, отправка прайсов двух филиалов (м. Смоленская и м. Тульская), отправка заявки администратору или переход к нему напрямую.
2. **Окрашивание и тонирование:** выбор нового или постоянного клиента. Для нового клиента собираются фотографии волос и история процедур; для постоянного — сведения о процедурах после последнего окрашивания. Заявка отправляется после нажатия «Записаться 🌸».
3. **Запись к конкретному мастеру:** выбор мастера и процедуры с переходом в соответствующий сценарий.
4. **Портфолио:** ссылки на работы мастеров.
5. **Админ-панель (`/admin`):** просмотр последних заявок и редактирование отдельных текстов бота.

## Стек и структура

| Компонент | Использование |
|---|---|
| Python | 3.11+ |
| Telegram | aiogram 3.x, Long Polling |
| База данных | SQLite через aiosqlite |
| Контейнер | Docker |
| Прайсы | PDF в `the_norka_bot/media/` |

Ключевые файлы:
- `amvera.yaml` — конфигурация Amvera в корне репозитория.
- `the_norka_bot/Dockerfile` — сборка контейнера.
- `the_norka_bot/requirements.txt` — Python-зависимости.
- `the_norka_bot/.env.example` — пример переменных окружения.
- `the_norka_bot/docker-compose.yml` — локальный запуск и развёртывание на VPS.

> **Важно:** бот работает через Long Polling. Для одного токена Telegram запускайте только один экземпляр приложения. Публичный домен и входящий HTTP-порт не нужны. FSM-состояния сейчас хранятся в памяти процесса, поэтому при перезапуске незавершённые диалоги могут сброситься.

---

## 🚀 Развёртывание на Amvera Cloud (PaaS)

Amvera — основной вариант размещения для текущей версии проекта.

### 1. Создать приложение

1. Откройте [личный кабинет Amvera](https://cloud.amvera.ru/).
2. Создайте проект типа **«Приложение»**.
3. Для текущего бота оставьте один экземпляр и используйте Long Polling. В регионе «Москва_1» не переключайте бота на Webhooks: текущая реализация использует Long Polling.
4. Выберите тариф с ресурсами от 1 ГБ RAM; при необходимости ресурсы можно увеличить позднее.

Документация: [Быстрый старт Amvera](https://docs.amvera.ru/applications/quick-start.html).

### 2. Подключить GitHub

Во вкладке **«Репозиторий»** проекта Amvera раскройте блок **«Подключить GitHub, GitLab, Bitbucket»**.

Для GitHub создайте [Fine-grained Personal Access Token](https://github.com/settings/personal-access-tokens/new):

1. Resource owner — `Sidakov21`.
2. Repository access — только `the_norka_salon_bot`.
3. Разрешения — `Contents: Read-only` и `Webhooks: Read and write` (сверяйтесь с [инструкцией Amvera](https://docs.amvera.ru/applications/git/webhooks.html), если интерфейс GitHub изменился).
4. Скопируйте токен и вставьте его в блок подключения GitHub в Amvera. По инструкции Amvera токен нужен и для публичных, и для приватных репозиториев.

В настройках подключения Amvera укажите:
- Git-сервис — **GitHub**;
- репозиторий — `Sidakov21/the_norka_salon_bot`;
- событие — **Push**;
- ветку GitHub — **main**;
- задайте секрет Webhook, скопируйте сформированный Amvera URL и примените настройки.

Затем откройте [Settings → Webhooks](https://github.com/Sidakov21/the_norka_salon_bot/settings/hooks) в GitHub и добавьте Webhook:

| Поле GitHub | Значение |
|---|---|
| Payload URL | URL, скопированный из Amvera |
| Content type | `application/json` |
| Secret | тот же секрет, что задан в Amvera |
| SSL verification | включено |
| Events | только Push events |

После настройки каждый push в выбранную ветку GitHub синхронизирует код с Amvera и запускает сборку.

> Не используйте **Force Pull** без необходимости: он может перезаписать историю репозитория Amvera историей GitHub. Подробнее: [официальная инструкция по GitHub Webhooks](https://docs.amvera.ru/applications/git/webhooks.html).

### 3. Добавить переменные окружения

Откройте вкладку **«Переменные»** в Amvera и добавьте:

| Переменная | Значение |
|---|---|
| `BOT_TOKEN` | токен бота от `@BotFather` |
| `ADMIN_IDS` | Telegram ID администраторов через запятую |
| `ADMIN_USERNAME` | username администратора без `@` |
| `DB_PATH` | `/data/bot.db` |
| `MEDIA_DIR` | `media` |
| `TIMEZONE` | `Europe/Moscow` |
| `LOG_LEVEL` | `INFO` |
| `MANAGER_CHAT_ID` | необязательно: ID чата для заявок |

`BOT_TOKEN` добавьте как **секрет**. Остальные параметры можно добавить как обычные переменные. Если `MANAGER_CHAT_ID` не задан, заявки отправляются администраторам из `ADMIN_IDS`.

После изменения переменных перезапустите приложение, чтобы они применились. Документация: [Переменные и секреты Amvera](https://docs.amvera.ru/applications/configuration/variables.html).

### 4. Сборка и постоянное хранилище

В корне репозитория уже есть `amvera.yaml`:

```yaml
build:
  dockerfile: the_norka_bot/Dockerfile

run:
  persistenceMount: /data
```

Dockerfile указывается относительно корня репозитория. **Не переносите `amvera.yaml` в `the_norka_bot/`.**

База SQLite использует абсолютный путь `/data/bot.db`. `/data` — постоянное хранилище Amvera: данные в нём сохраняются между пересборками и перезапусками.

PDF-прайсы уже находятся в Git в `the_norka_bot/media/` и включаются в Docker-образ. При `MEDIA_DIR=media` приложение находит их в `/app/media`. Загружать прайсы отдельно в Data не требуется.

- `/app` — файлы приложения внутри контейнера; они обновляются при сборке.
- `/data` — постоянное хранилище; здесь находится SQLite.

Документация: [Docker на Amvera](https://docs.amvera.ru/applications/configuration/docker.html) · [Хранилище и пути](https://docs.amvera.ru/applications/storage.html).

### 5. Запуск и проверка

После настройки Webhook отправьте новый commit в `main`. Amvera должна синхронизировать код, начать сборку и затем запустить приложение. Если код уже закоммичен, но сборка не стартовала, выполните обычный **Pull** в блоке подключения репозитория и запустите сборку вручную.

Проверьте:
1. Во вкладке **«Лог сборки»** нет ошибок установки зависимостей или Docker COPY.
2. В **«Логе приложения»** появились сообщения `Инициализация базы данных SQLite...` и `Запуск поллинга Telegram-бота «The Norka»...`.
3. Бот отвечает на `/start`.
4. Отправляются оба PDF-прайса.
5. Заявка с фотографиями доходит до администратора.
6. Команда `/admin` открывает админ-панель.
7. После перезапуска приложения база и ранее сохранённые заявки остаются на месте.

Документация: [логи запуска](https://docs.amvera.ru/applications/run.html) · [логи сборки](https://docs.amvera.ru/applications/build.html).

### Обновление приложения на Amvera

1. Внести изменения в код локально.
2. Сделать commit и push в GitHub, ветка `main`.
3. Дождаться синхронизации, сборки и запуска Amvera.
4. Проверить логи приложения.

Не храните рабочую SQLite-базу в Git или внутри папки приложения — для неё используется только `/data`.

---

## 🌐 Развёртывание на VPS (альтернативный вариант)

VPS подходит, если нужен полный контроль над сервером и готовность самостоятельно обслуживать Linux, Docker, обновления, безопасность и резервные копии.

### 1. Подготовить сервер

1. Арендуйте VPS с Linux, например Ubuntu 22.04/24.04.
2. Установите Docker Engine и Docker Compose plugin по [официальной инструкции Docker](https://docs.docker.com/engine/install/).
3. Убедитесь, что сервер может устанавливать исходящие соединения с Telegram Bot API. Доступность зависит от сети и региона провайдера; при необходимости отдельно настройте прокси.

### 2. Скачать проект и настроить окружение

```bash
git clone https://github.com/Sidakov21/the_norka_salon_bot.git
cd the_norka_salon_bot/the_norka_bot

cp .env.example .env
mkdir -p data
```

Откройте `.env` и заполните реальные значения:
- `BOT_TOKEN` — токен от `@BotFather`;
- `ADMIN_IDS` — Telegram ID администраторов через запятую;
- `ADMIN_USERNAME` — username администратора без `@`;
- `MANAGER_CHAT_ID` — необязательно, ID чата для заявок.

Не загружайте заполненный `.env` в GitHub.

### 3. Запустить бота

Находясь в папке `the_norka_bot/`, выполните:

```bash
docker compose up -d --build
docker compose logs -f --tail=100
```

Текущий `docker-compose.yml` собирает образ с контекстом корня репозитория, подключает `./data` к `/data` и `./media` к `/app/media`. Поэтому база и прайсы доступны приложению по тем же путям, что и на Amvera.

### Обновление на VPS

```bash
cd /path/to/the_norka_salon_bot
git pull
cd the_norka_bot
docker compose up -d --build
docker compose logs -f --tail=100
```

### Остановка

```bash
cd the_norka_bot
docker compose down
```

`docker compose down` останавливает контейнер, но не удаляет каталог `data/`. Не удаляйте `the_norka_bot/data/`, если хотите сохранить SQLite-базу. Перед удалением проекта сделайте резервную копию базы.

---

## 🛠 Локальный запуск без Docker

1. Установите Python 3.11+ и перейдите в папку бота:

   ```bash
   cd the_norka_bot
   python -m venv .venv
   ```

2. Активируйте виртуальное окружение:

   Windows PowerShell:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```

   Linux/macOS:
   ```bash
   source .venv/bin/activate
   ```

3. Установите зависимости, создайте `.env` на основе примера, заполните его и запустите бота:

   ```bash
   pip install -r requirements.txt
   cp .env.example .env
   python -m bot.main
   ```

## Резервное копирование

На VPS регулярно копируйте SQLite-файл `the_norka_bot/data/bot.db` в отдельное место хранения. На Amvera не полагайтесь только на доступные в панели резервные копии: периодически скачивайте или экспортируйте `/data/bot.db` и храните копию отдельно.

## Безопасность

- Никогда не коммитьте `.env`, Telegram-токен или реальные секреты.
- Выдавайте доступ к админ-панели только доверенным пользователям через `ADMIN_IDS`.
- Ограничивайте доступ к резервным копиям: база содержит персональные данные клиентов.
