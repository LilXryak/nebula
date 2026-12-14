# 🌌 Nebula — Self-hosted video calls and group chat

**English** · [Русский](README.ru.md)

Nebula is a self-hosted workspace for browser-based video calls, persistent text and voice channels, and group messaging. Run it on your own VPS or home server. Guests can join an invited room in their browser without registering, installing an app, or entering the server-wide password.

The interactive installer supports Ubuntu and Debian, with deployment under a domain, directly by IP, or behind an existing HTTPS reverse proxy. Optional Coturn integration provides a WebRTC relay when a direct connection is unavailable.

## Screenshots

Screenshots from a local Nebula instance with demo data.

**Workspace**

![Nebula workspace with text chat, voice channels, and a pinned message](docs/images/workspace.webp)

**Call room**

![Nebula call room with two demo participants and the call controls](docs/images/call.webp)

## Features

### Workspace and guest access

- Persistent text chats and voice channels. The first launch creates a default text chat and voice room.
- Live voice-channel presence in the sidebar. You can stay in a voice channel while browsing other chats, using the compact **VoiceMiniBar** controls.
- Temporary guest rooms with shareable links, six-digit codes, and QR codes. Guests open `/join/<code>` in a browser. Rooms can have a separate access code.

### Group chat

- File and image uploads up to 20 MB, via the upload button, drag and drop, or Ctrl+V. Images open in a fullscreen preview.
- Voice messages with in-browser recording, a timer, a waveform, and an inline player.
- Pinned messages, search by message text or filename, replies, emoji reactions, typing indicators, and optional notification sounds.

### Voice and video

- WebRTC mesh calls, with a default room limit of 12 and a configurable maximum of 30. Actual capacity depends on participants’ devices and network connections.
- Screen sharing, hand raising, reactions, and connection-quality monitoring.
- Per-participant volume from 0% to 200%, saved on your device, plus an active-speaker indicator and push-to-talk via the Space key.

### Administration

- Separate server-access and admin passwords. The server-access password can be disabled; the admin password protects the settings panel.
- Built-in settings for the workspace name, passwords, participant limits, and STUN/TURN configuration.
- Responsive layout, light and dark themes, and installation as a progressive web app (PWA).

## Architecture

| Path | Role |
| :--- | :--- |
| `backend/` | Django 5, Channels, and Daphne for REST and WebSocket traffic. PostgreSQL and Redis in production; SQLite and an in-memory channel layer for local development. |
| `nebula-frontend/` | Vue 3, Pinia, Tailwind CSS, WebRTC, and PWA. |
| `nginx.conf.template` / `nginx.http.conf.template` | HTTPS and HTTP templates for Nginx. |
| `coturn/` | TURN/TURNS configuration templates. |
| `docker-compose.yml` / `docker-compose.dev.yml` | Production and local development stacks. |
| `deploy.sh` | Interactive installation and upgrades on Ubuntu or Debian. |
| `run-local.ps1` / `run-local.sh` | Local development without Docker on Windows or Linux/macOS. |

## Quick start

### 1. Deploy on Ubuntu or Debian

A small VPS with 1–2 vCPUs and 1–2 GB of RAM is a starting point for light use.

```bash
git clone https://github.com/LilXryak/nebula.git
cd nebula
sudo bash deploy.sh
```

The installer offers three deployment modes:

1. **Domain or subdomain with Let’s Encrypt.** The installer obtains and renews a certificate for Nginx and Coturn.
2. **Direct IP with self-signed HTTPS.** Use this if you do not have a domain. Browsers and devices must trust the certificate to use HTTPS features reliably.
3. **HTTP behind an external HTTPS proxy.** Use this with Cloudflare Tunnel, Traefik, Caddy, or an external Nginx instance, or for testing.

The wizard configures the server-access password and the separate admin password, room limits, and optional Coturn and UFW rules. Re-run `sudo bash deploy.sh` to update while retaining `.env` and the database.

### 2. Run locally without Docker

Install Python 3.10+ and Node.js 18+. PostgreSQL and Redis are not required for this mode.

**Windows (PowerShell):**

```powershell
.\run-local.ps1
```

**Linux / macOS:**

```bash
bash run-local.sh
```

The scripts create `backend/.venv`, install dependencies, apply SQLite migrations, and start:

- Frontend: `http://localhost:5173`
- Backend API: `http://127.0.0.1:8000/api/`
- Default local access and admin password: `admin123`. Do not expose a development instance with its default credentials.

### 3. Run locally with Docker

This mode does not require a domain, TLS certificate, or `.env` file.

```bash
docker compose -f docker-compose.dev.yml up --build
```

Open `http://localhost:8080`. The development access and admin password is `admin123`.

## TURN and TURNS

A direct WebRTC connection may fail on mobile or restrictive networks. Nebula can use Coturn to relay media instead.

| Port | Purpose |
| :--- | :--- |
| `5349/tcp` | TURNS over TLS, with a server certificate. |
| `3478/tcp` and `3478/udp` | Standard TURN/STUN. |
| `49152–49252/udp` | Media relay ports. |

Enable Coturn in `deploy.sh` to configure relay URLs, certificates where available, and firewall rules. For manual setup, fill in the `TURN_*` variables in [env.example](env.example), then start the TURN profile:

```bash
docker compose --profile turn up -d
```

## Maintenance

```bash
# Service status and logs
docker compose ps
docker compose logs -f

# Restart or stop
docker compose restart
docker compose down

# Update while keeping .env and the database
git pull
sudo bash deploy.sh

# Back up PostgreSQL
docker compose exec db pg_dump -U postgres nebula_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore PostgreSQL from a backup
docker compose exec -T db psql -U postgres nebula_db < backup_file.sql
```

## Further reading

- [QUICK_START.md](QUICK_START.md): short setup guide for local development, Docker, and production.
- [INSTALLATION.md](INSTALLATION.md): deployment modes, environment variables, Coturn, firewall setup, and troubleshooting.
- [env.example](env.example): configuration reference.

The linked guides currently use Russian.
