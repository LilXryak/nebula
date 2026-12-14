# 🛠️ Nebula — Подробное руководство по установке и настройке

Nebula поддерживает развёртывание на **Ubuntu (20.04 / 22.04 / 24.04)** и **Debian (11 / 12)** через интерактивный мастер `deploy.sh`, ручную настройку через Docker Compose, а также локальный запуск одной командой без Docker.

---

## 📋 Системные требования

- **ОС сервера:** Ubuntu 20.04+ или Debian 11+ (для продакшена); Windows / Linux / macOS (для локального запуска).
- **RAM:** минимум 1 ГБ, рекомендуется **2 ГБ+** (с запасом для PostgreSQL, Redis, Nginx и Coturn).
- **CPU:** 1–2 ядра.
- **Диск:** от 10 ГБ свободного места (плюс запас под загружаемые в чат файлы/картинки/голосовые — до 20 МБ на файл).
- **Сеть:**
  - Режим 1 (Let's Encrypt): домен или поддомен с DNS A-записью на IP сервера и открытые порты `80`, `443`.
  - Режим 2 (по IP): домен **не нужен**, достаточно белого IPv4 и открытых портов `80`, `443`.
  - Встроенный Coturn (`TURN` + `TURNS`): порты `3478` (TCP/UDP), `5349` (TCP/UDP для TLS/TURNS) и `49152–49252` (UDP).

---

## 🚀 Автоматическая установка на сервер (Рекомендуется)

```bash
git clone https://github.com/LilXryak/nebula.git
cd nebula
sudo bash deploy.sh
```

### Что делает мастер `deploy.sh`

1. Проверяет ОС (Ubuntu или Debian) и при необходимости устанавливает **Docker Engine** и **Docker Compose Plugin** из официального репозитория вашего дистрибутива.
2. При повторном запуске на уже настроенном сервере предлагает:
   - **Обновить и перезапустить** с сохранением текущего `.env` и базы данных;
   - **Перенастроить параметры заново**, бережно сохранив пароль PostgreSQL и `SECRET_KEY`.
3. Предлагает выбрать один из **3 режимов развёртывания**:

#### Режим 1: Продакшен с доменом + автоматический SSL (Let's Encrypt)
- Поддерживает корневые домены (`example.com`) и поддомены (`meet.example.com`, `call.team.org`).
- Для поддоменов **не запрашивает** лишний `www.meet.example.com`. Для корневого домена спрашивает, нужен ли `www.`.
- Автоматически устанавливает `certbot`, получает сертификат через `--standalone` и настраивает автообновление в `/etc/cron.d/nebula-certbot-renew` (с перезапуском Nginx и Coturn).
- Подключает HTTPS-шаблон `nginx.conf.template` с редиректом `HTTP -> HTTPS` и `client_max_body_size 25M` (для файлов и голосовых до 20 МБ).

#### Режим 2: Быстрый старт по IP / без домена (самоподписанный HTTPS)
- Браузеры разрешают доступ к камере и микрофону (WebRTC `getUserMedia`) **только по HTTPS** (кроме `localhost`).
- Мастер сам определяет внешний IP сервера и генерирует самоподписанный сертификат на 825 дней через `openssl` (с `subjectAltName=IP:<ваш_ip>`) в папку `./certs/`.
- Сертификат автоматически используется и в Nginx, и в Coturn (для TURNS 5349).
- При первом открытии `https://<ваш_ip>` в браузере достаточно один раз подтвердить исключение безопасности («Дополнительно → Перейти на сайт»).

#### Режим 3: HTTP-режим (за внешним прокси или для теста)
- Подключает шаблон `nginx.http.conf.template` (только порт 80, без встроенного SSL, `client_max_body_size 25M`).
- Удобно при работе за **Cloudflare Tunnel**, **Traefik**, **Caddy** или внешним Nginx, которые сами завершают TLS.
- Шаблон сохраняет заголовок `X-Forwarded-Proto` от внешнего прокси, а мастер корректно выставляет `SESSION_COOKIE_SECURE` и `CSRF_COOKIE_SECURE`.
- Если в этом режиме включён Coturn, контейнер автоматически отключает TLS-порт 5349 (`no-tls`/`no-dtls`) и запускается на `3478/tcp+udp` без ошибок.

4. Интерактивно настраивает параметры приложения (с удобными значениями по умолчанию по `Enter`):
   - **Общий пароль входа на сервер** (`REQUIRE_ACCESS_PASSWORD` / `DEFAULT_ACCESS_PASSWORD`) — защищает доступ к Workspace (гостевые комнаты при этом могут принимать гостей по прямой ссылке без пароля сервера).
   - **Отдельный пароль администратора** (`DEFAULT_ADMIN_PASSWORD`) — защищает встроенную панель «Настройки» (`/api/settings/`), не давая обычным участникам менять настройки сервера.
   - **Лимит участников в комнате** (`MAX_PARTICIPANTS_PER_ROOM`, `2–30`, по умолчанию `12`).
   - **Встроенный TURN/TURNS-сервер (`coturn`)**: автоопределение внешнего IP, генерация логина/пароля, формирование `TURN_URLS` с `turns:...:5349?transport=tcp` + `turn:...:3478?transport=tcp` + `turn:...:3478?transport=udp`, открытие портов UFW и запись `COMPOSE_PROFILES=turn` в `.env`.

---

## 📡 Встроенный Coturn с защитой от блокировок UDP (TCP + TLS / TURNS 5349)

В мобильных сетях (4G/5G), за строгим корпоративным NAT и при провайдерском троттлинге/блокировке UDP обычный STUN или даже UDP-TURN может не работать.

Контейнер `coturn` в Nebula настроен на **трёхуровневый fallback**:
1. **`turns:<host>:5349?transport=tcp`** — шифрованный TURN поверх TCP+TLS (использует SSL-сертификаты сервера, проходит там, где режут UDP).
2. **`turn:<host>:3478?transport=tcp`** — TURN поверх TCP.
3. **`turn:<host>:3478?transport=udp`** — TURN поверх UDP (минимальная задержка).

### Как включить вручную (если пропустили при установке)

1. Откройте `.env` и заполните блок TURN:
   ```env
   TURN_URLS=turns:meet.example.com:5349?transport=tcp,turn:meet.example.com:3478?transport=tcp,turn:meet.example.com:3478?transport=udp
   TURN_USERNAME=nebula
   TURN_CREDENTIAL=ваш-надёжный-случайный-пароль
   TURN_EXTERNAL_IP=203.0.113.10
   TURN_REALM=meet.example.com
   TURN_CERT_PATH=/etc/letsencrypt/live/meet.example.com/fullchain.pem
   TURN_KEY_PATH=/etc/letsencrypt/live/meet.example.com/privkey.pem
   COMPOSE_PROFILES=turn
   ```
   *(Для самоподписанных сертификатов в `./certs/` укажите `TURN_CERT_PATH=/etc/coturn/certs/fullchain.pem` и `TURN_KEY_PATH=/etc/coturn/certs/privkey.pem`.)*
2. Откройте порты в файрволе (UFW и в панели вашего хостинга):
   ```bash
   sudo ufw allow 3478/tcp
   sudo ufw allow 3478/udp
   sudo ufw allow 5349/tcp
   sudo ufw allow 5349/udp
   sudo ufw allow 49152:49252/udp
   ```
3. Запустите стек:
   ```bash
   docker compose up -d
   ```

Конфигурация Coturn собирается из шаблона [coturn/turnserver.conf.template](coturn/turnserver.conf.template). Если SSL-сертификаты не найдены, контейнер автоматически отключает TLS и запускается на порту `3478` без падений. Также STUN/TURN-серверы можно редактировать на лету в веб-панели **«Настройки»** (после ввода пароля администратора).

---

## 🧩 Ручная настройка через Docker Compose

1. Скопируйте пример конфигурации:
   ```bash
   cp env.example .env
   ```
2. Отредактируйте `.env`:
   - Задайте надёжные `SECRET_KEY` и `POSTGRES_PASSWORD`.
   - Задайте `DEFAULT_ACCESS_PASSWORD` (вход на сервер) и отдельный `DEFAULT_ADMIN_PASSWORD` (панель настроек).
   - При необходимости измените `MAX_UPLOAD_MB` (по умолчанию `20`, в Nginx установлено `client_max_body_size 25M`).
   - Укажите `DOMAIN_NAME`, `SERVER_NAMES`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`.
   - Выберите шаблон Nginx:
     - `NGINX_TEMPLATE=https` — `nginx.conf.template` (нужны `SSL_CERT_PATH` и `SSL_KEY_PATH`, плюс `LETSENCRYPT_DIR=/etc/letsencrypt` или `SSL_CERTS_DIR=./certs`).
     - `NGINX_TEMPLATE=http` — `nginx.http.conf.template` (порт 80).
3. Соберите и запустите:
   ```bash
   docker compose up --build -d
   ```
4. При необходимости создайте суперпользователя для `/admin/`:
   ```bash
   docker compose exec backend python manage.py createsuperuser
   ```

> **Примечание:** в Docker Compose используется встроенный механизм шаблонов `nginx:alpine` (`envsubst`). Редактировать `nginx.conf` вручную не нужно — достаточно переменных в `.env`.

---

## 💻 Локальный запуск (для разработки и тестирования)

### Вариант A: одной командой без Docker (SQLite + Vite)
- **Windows:** `.\run-local.ps1`
- **Linux / macOS:** `bash run-local.sh`

Поднимает backend (Daphne ASGI на `127.0.0.1:8000` с `USE_SQLITE=True DEBUG=True`) и frontend (Vite на `http://localhost:5173` с проксированием `/api`, `/ws` и `/media` на backend).

### Вариант B: локально в Docker по HTTP
```bash
docker compose -f docker-compose.dev.yml up --build
```
Доступно по адресу `http://localhost:8080`, файл `.env` не требуется.

---

## 🔄 Обновление и резервное копирование

### Обновление
```bash
git pull origin main
sudo bash deploy.sh
# Выберите пункт 1: «Обновить и перезапустить Nebula с текущим .env»
```

Или вручную:
```bash
git pull origin main
docker compose build
docker compose up -d --remove-orphans
```
Миграции базы данных и сбор статики выполняются автоматически при старте контейнера `backend`.

### Резервное копирование БД и вложений
```bash
# Создание дампа PostgreSQL
docker compose exec db pg_dump -U postgres nebula_db > nebula_backup_$(date +%Y%m%d_%H%M%S).sql

# Восстановление PostgreSQL
docker compose exec -T db psql -U postgres nebula_db < nebula_backup_YYYYMMDD_HHMMSS.sql
```
Загруженные в чаты файлы, картинки и голосовые сообщения хранятся в Docker volume `media_volume` (`/app/media/room_attachments/`).

---

## 🩺 Решение частых проблем

### 1. Не выдаётся сертификат Let's Encrypt
- Убедитесь, что DNS A-запись домена указывает на IP сервера (`dig +short meet.example.com`).
- Проверьте, что порт `80` свободен и открыт в файрволе провайдера (Security Groups / Firewall).

### 2. Не работает камера/микрофон или запись голосовых при заходе по IP
- Браузеры разрешают `getUserMedia` / `MediaRecorder` **только по HTTPS** (кроме `localhost`).
- Используйте **Режим 2** (`deploy.sh` с самоподписанным HTTPS) или **Режим 1** (домен + Let's Encrypt).

### 3. Участники видят друг друга в чате, но голос/видео не соединяется
- Вероятно, мешает симметричный NAT, мобильный оператор или троттлинг UDP.
- Включите встроенный **Coturn** с **TURNS 5349/TCP** и проверьте, что в файрволе (UFW и у хостера) открыты `5349/tcp`, `3478/tcp`, `3478/udp`, `49152–49252/udp`, а `TURN_EXTERNAL_IP` совпадает с публичным IP сервера.

### 4. Ошибка 413 (Request Entity Too Large) при отправке файла или голосового
- В шаблонах `nginx.conf.template` и `nginx.http.conf.template` уже задан `client_max_body_size 25M;` (для лимита бэкенда `MAX_UPLOAD_MB=20`).
- Если перед Nebula стоит ваш внешний Nginx/Traefik/Cloudflare, увеличьте лимит тела запроса и на внешнем прокси.

### 5. Не сохраняется вход (выбрасывает на экран логина) в HTTP-режиме
- При чистом `http://` без внешнего HTTPS-прокси и `DEBUG=False` укажите в `.env`:
  ```env
  SESSION_COOKIE_SECURE=False
  CSRF_COOKIE_SECURE=False
  ```
  и выполните `docker compose up -d backend`.

### 6. Диагностика контейнеров
```bash
docker compose ps
docker compose logs -f backend
docker compose logs -f nginx
docker compose logs -f coturn
```
