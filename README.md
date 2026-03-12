# XIQ Guest Pass Manager

A web application for issuing Wi-Fi guest passes via the ExtremeCloud IQ (XIQ) API. Staff can create guest accounts through a guided 3-step flow (fill → review → send) that delivers branded credential emails directly to guests.

## Features

- **3-step guest pass flow** — fill in details, review before sending, success confirmation
- **Branded emails** — HTML email with organisation logo, colours, and connection instructions
- **Live XIQ data** — user list and access groups pulled directly from the XIQ API
- **i18n** — English and Spanish, auto-detected from browser or manually selected
- **Customisable branding** — colours, logo, and organisation name via environment variables

---

## Deployment

### Prerequisites

- Docker and Docker Compose
- ExtremeCloud IQ account credentials
- An SMTP server for outbound email

### 1. Clone the repository

```bash
git clone <repo-url>
cd xiq-gest-app
```

### 2. Create the environment file

Copy the example and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# ── Security ──────────────────────────────────────────────────────────────
SECRET_KEY=change-this-to-a-long-random-string

# ── Branding ──────────────────────────────────────────────────────────────
ORGANIZATION_NAME=Acme Corp
LOGO_URL=                        # optional: public URL to your logo image
PRIMARY_COLOR=#7A0CE8            # button / accent colour (hex)
HEADER_COLOR=#4B0082             # navigation bar colour (hex)
WIFI_SSID=AcmeGuest              # shown in guest credential emails

# ── SMTP (for guest credential emails) ───────────────────────────────────
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USER=noreply@example.com
SMTP_PASSWORD=your-smtp-password
SMTP_FROM=noreply@example.com
```

### 3. Create the data directory

```bash
mkdir -p data
```

The `data/` folder stores SMTP test configs (`mail_configs.json`) and user–config associations (`user_assoc.csv`). It is mounted into the container as a volume so data persists across restarts.

#### Optional: SMTP test configs

Create `data/mail_configs.json` if you want to use the `/test_smtp` route:

```json
[
  {
    "id": "default",
    "is_default": true,
    "host": "smtp.example.com",
    "port": 587,
    "user": "noreply@example.com",
    "password": "secret",
    "from_email": "noreply@example.com"
  }
]
```

### 4. Build and start

```bash
docker compose up -d
```

The application is available at **http://localhost:8080**.

### 5. Log in

Use your ExtremeCloud IQ credentials. The app authenticates against the XIQ API — no local user database is required.

---

## Environment variables reference

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | `change-me-in-production` | Session signing key — **must** be changed in production |
| `ORGANIZATION_NAME` | `Organisation` | Displayed in the UI header and emails |
| `LOGO_URL` | _(none)_ | Public URL to a logo image (PNG/SVG recommended, ~40 px tall) |
| `PRIMARY_COLOR` | `#7A0CE8` | Accent colour for buttons and email highlights |
| `HEADER_COLOR` | `#4B0082` | Navigation bar background colour |
| `WIFI_SSID` | _(empty)_ | Network name shown in guest credential emails |
| `SMTP_HOST` | _(empty)_ | SMTP server hostname |
| `SMTP_PORT` | `587` | SMTP port (587 = STARTTLS) |
| `SMTP_USER` | _(empty)_ | SMTP authentication username |
| `SMTP_PASSWORD` | _(empty)_ | SMTP authentication password |
| `SMTP_FROM` | _(empty)_ | `From:` address on outbound emails |

---

## Development

### Run locally (without Docker)

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -r requirements.txt

# Set env vars (or export them individually)
export ORGANIZATION_NAME="Dev Org"
export SECRET_KEY="dev-secret"
# ... other vars ...

uvicorn app.main:app --reload --port 8080
```

### Adding a new language

1. Create `app/locales/<code>.json` (e.g. `fr.json`) using `en.json` as a template.
2. Translate all values. Keys must remain unchanged.
3. Restart the server — the new locale is detected automatically.

---

## Architecture overview

```
app/
├── main.py              # FastAPI app, middleware, router registration
├── config.py            # CustomerConfig dataclass loaded from env vars
├── i18n.py              # JSON-based i18n: locale detection, t() Jinja2 global
├── locales/             # en.json, es.json
├── routes/
│   ├── auth.py          # GET/POST /login, GET /logout
│   ├── users.py         # 3-state guest pass flow + user list/delete
│   ├── groups.py        # GET /groups
│   ├── locale.py        # POST /set-locale
│   └── smtp_test.py     # GET /test_smtp
├── services/
│   ├── xiq_client.py    # XIQ REST API wrapper (login, list/create/delete users, groups)
│   ├── email.py         # EmailService — renders email_guest.html and sends via SMTP
│   ├── config_store.py  # SMTP configs from data/mail_configs.json
│   ├── smtp_mailer.py   # Low-level send_email() helper
│   └── user_assoc.py    # Maps XIQ username → mail config ID
├── templates/           # Jinja2 HTML templates
├── static/css/          # Component CSS library
└── utils/
    └── generate_password.py  # generate_password(), generate_username(email)
```
