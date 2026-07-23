# AI Rental & Property Purchase Chatbot

An AI-powered chatbot that helps users find PGs, rooms, flats, and houses for
**rent or purchase**. Users describe what they want in plain language — typed
or spoken — and the bot extracts their requirements, ranks every matching
property with a **match % score**, and offers smart suggestions when nothing
matches exactly. Property owners can list, manage, and delete their own
listings directly from the site.

Built with **Django + SQLite**, deployed on **AWS EC2 + S3**.

---

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [How it works](#how-it-works)
4. [Project structure](#project-structure)
5. [Local setup — step by step](#local-setup--step-by-step)
6. [Deploying to AWS (EC2 + S3)](#deploying-to-aws-ec2--s3)
7. [Database design](#database-design)
8. [API reference](#api-reference)
9. [Troubleshooting](#troubleshooting)
10. [Roadmap](#roadmap)

---

## Features

- 🗣️ **Natural language chat** — type or speak requirements in casual,
  grammatically imperfect English (e.g. "need 2bhk pune under 20k near
  metro") and get correctly parsed results
- 🎯 **Match score** — every returned property shows a % score representing
  exactly how many of *your stated* criteria it satisfies
- 💡 **Smart suggestions** — when nothing scores well, the bot automatically
  relaxes budget/bedroom constraints and offers close alternatives instead of
  a dead end
- 🎙️ **Voice input & output** — speak your query via the mic button, and
  have the bot's reply read back to you, no external voice API needed
- 🏠 **Owner portal** — any logged-in user can list, view, and delete their
  own properties (title, price, images, amenities) without needing admin
  access
- 📅 **Booking system** — schedule a property visit directly from a match
  result; bookings are saved per user
- 🔐 **Authentication** — registration, login, logout, per-user chat history
  and bookings
- 🛠️ **Admin dashboard** — Django's built-in admin panel for managing users,
  properties, and bookings at a glance

---

## Tech stack

| Layer | Technology | Why |
|---|---|---|
| Backend framework | Django (Python) | Built-in auth, ORM, admin panel, and form handling — less boilerplate for a project with users, listings, and bookings |
| Database | SQLite | Zero-setup, single-file database, well suited to this scale; can be swapped for PostgreSQL later with a one-line settings change |
| NLP / filter extraction | Regex + keyword matching (pure Python) | Works fully offline, no API cost, tolerant of messy grammar; designed to be swappable for a real LLM later without touching the rest of the app |
| Voice | Browser Web Speech API (`SpeechRecognition`, `speechSynthesis`) | Built into Chrome/Edge, no backend or third-party service required |
| Frontend | HTML, CSS, vanilla JS (fetch API) | No framework overhead for a project this size |
| Hosting | AWS EC2 (Ubuntu) | Full control over the server, free-tier eligible |
| Static & media storage | AWS S3 | Decouples CSS/JS/images from the app server so the server stays stateless and can scale independently |
| App server | Gunicorn | Production-grade WSGI server that actually runs Django reliably (Django's built-in dev server isn't meant for production traffic) |
| Reverse proxy | Nginx | Public-facing entry point; forwards requests to Gunicorn, handles connection management |
| Access control | IAM roles | EC2 authenticates to S3 without any hardcoded AWS keys in the codebase |

---

## How it works

### 1. NLP extraction (`chatbot/nlp_utils.py`)

`extract_filters(text, known_cities)` runs a series of regex/keyword passes
over the raw message and returns **only the fields the user actually
mentioned** — this matters, because it's also what makes the match score
fair (see below).

| Field | How it's detected |
|---|---|
| `city` | matched against distinct cities already in the `Property` table |
| `property_type` | keywords: pg, room, flat, apartment, house, villa, bhk (word-boundary matched, so "bedroom" never falsely matches "room") |
| `purpose` | only set to `Rent`/`Buy` if the user actually says a rent/buy word — **no forced default**, so ambiguous queries search both |
| `budget` | numbers near trigger words (under/below/budget/around), handles `15000`, `15k`, `20 lakh`, `70 lakhs` |
| `bedrooms` | `\d+\s*bhk` or `\d+\s*bedroom`; matched as "at least N" (a 3BHK satisfies someone asking for 2BHK) |
| `furnished` | furnished / semi furnished / unfurnished |
| `parking` | explicit "parking" mention, checked against the property's actual parking field |
| `amenities` | keyword list (metro, hospital, college, gym, wifi, garden, cctv, swimming pool, etc.), word-boundary matched to avoid false substring matches |

Because it's regex-based rather than a strict grammar parser, "i need a 2bhk
in pune under 20k" and "need 2 bhk pune budget 20000" both parse identically
— typos and casual phrasing don't break it.

**Swapping in a real LLM later:** replace the body of `extract_filters()`
with an OpenAI/Bedrock call that returns the same dict shape. Nothing else
in the app needs to change — the view and scoring logic only care about the
dict, not how it was produced.

### 2. Match scoring (`score_property()` in `nlp_utils.py`)

```
score = (criteria matched ÷ criteria mentioned) × 100
```

Only criteria the user **actually mentioned** count toward the denominator —
a user who never mentioned furnishing is never penalized for a property's
furnishing status. This is what makes a "100% match" mean something
specific and trustworthy rather than an arbitrary number.

### 3. Suggestions (`rank_properties()`)

If fewer than 3 properties score ≥ 50%, the function re-runs scoring with
relaxed filters (budget +20%, bedroom constraint dropped) and returns those
labeled `is_suggestion: True`, so the bot always has something useful to say
instead of "no results found."

### 4. Voice (`chatbot/static/chatbot/js/chat.js`)

Two independent browser APIs, entirely client-side:
- **Speech-to-text** — `SpeechRecognition` transcribes mic input and sends
  it as a chat message automatically
- **Text-to-speech** — `speechSynthesis` reads the bot's reply aloud

The mic button disables itself with a message if the browser doesn't
support `SpeechRecognition` (e.g. Firefox), so typing always works as a
fallback.

### 5. Owner portal

Any logged-in user can visit **List a property** to add a listing via a
Django form (`chatbot/forms.py`), including image upload. Listings appear
under **My properties**, where the owner can delete them. New listings are
immediately searchable by the chatbot — no extra step needed.

### 6. Request flow, end to end

```
User types/speaks a query
        │
        ▼
POST /api/chat/  (chat_api view)
        │
        ▼
extract_filters()  →  structured filter dict
        │
        ▼
Property.objects.filter(...)  (narrowed by purpose if specified)
        │
        ▼
rank_properties()  →  scored + sorted results (+ suggestions if needed)
        │
        ▼
JSON response  →  rendered as property cards with match % badges
        │
        ▼
User clicks "Book visit"  →  POST /api/book/<id>/  →  Booking saved
```

---

## Project structure

```
rental_chatbot/
├── manage.py
├── requirements.txt
├── db.sqlite3                        (created after migrate)
├── rental_chatbot/                   project settings, root urls
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
└── chatbot/
    ├── models.py                     Property, Booking, ChatMessage
    ├── forms.py                      PropertyForm (owner listing form)
    ├── nlp_utils.py                  extraction + match scoring engine
    ├── views.py                      chat_api, book_property, add_property, auth views
    ├── urls.py
    ├── admin.py
    ├── management/commands/seed_properties.py
    ├── templates/chatbot/
    │   ├── base.html
    │   ├── chat.html
    │   ├── add_property.html
    │   ├── my_properties.html
    │   ├── login.html / register.html
    │   └── bookings.html
    └── static/chatbot/
        ├── css/style.css
        └── js/chat.js
```

---

## Local setup — step by step

### 1. Clone and set up the environment

```bash
git clone https://github.com/yourusername/rental_chatbot.git
cd rental_chatbot
python3 -m venv venv
source venv/bin/activate      # venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### 2. Create the database

```bash
python3 manage.py migrate
```

Creates `db.sqlite3` with all tables — users, properties, bookings, chat
history.

### 3. Load sample data

```bash
python3 manage.py seed_properties
```

Creates a demo owner (`demo_owner` / `demopass123`) and 8 sample listings
across Mumbai, Pune, and Bangalore.

### 4. (Optional) Create an admin account

```bash
python3 manage.py createsuperuser
```

Log in at `/admin/` for direct database management.

### 5. Run the server

```bash
python3 manage.py runserver
```

Visit `http://127.0.0.1:8000/` — you'll be redirected to `/login/`.

### 6. Try it

Log in, then type or speak something like:

> "need 2bhk flat in pune under 20000 near metro"

You'll see ranked property cards with match score badges. Try **List a
property** to add your own listing, and **Book visit** on any result to
test the booking flow.

---

## Deploying to AWS (EC2 + S3)

This is the actual production setup used for this project.

### Part 1 — EC2: run the app

1. Launch an Ubuntu 22.04 EC2 instance (t2.micro is free-tier eligible),
   with a security group allowing inbound **SSH (22)** and **HTTP (80)**.
2. SSH in and install dependencies:
   ```bash
   sudo apt update && sudo apt install -y python3-pip python3-venv nginx git
   ```
3. Clone the repo and set up the virtual environment:
   ```bash
   git clone https://github.com/yourusername/rental_chatbot.git
   cd rental_chatbot
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   pip install gunicorn boto3 django-storages
   ```

### Part 2 — S3: static & media storage

1. Create an S3 bucket (globally unique name), keep "Block public access"
   on initially.
2. Create an IAM role for EC2 (trusted entity: EC2, policy:
   `AmazonS3FullAccess` or a bucket-scoped custom policy), and attach it to
   the EC2 instance under **Actions → Security → Modify IAM role**. This
   lets Django talk to S3 with zero hardcoded credentials.
3. In the bucket → **Permissions → Object Ownership**, set to **Bucket
   owner enforced** (avoids ACL conflicts with the bucket policy).
4. Add a bucket policy granting public read on `static/` and `media/` only:
   ```json
   {
       "Version": "2012-10-17",
       "Statement": [{
           "Sid": "PublicReadStaticAndMedia",
           "Effect": "Allow",
           "Principal": "*",
           "Action": "s3:GetObject",
           "Resource": [
               "arn:aws:s3:::YOUR-BUCKET-NAME/static/*",
               "arn:aws:s3:::YOUR-BUCKET-NAME/media/*"
           ]
       }]
   }
   ```

### Part 3 — Wire Django to S3

In `settings.py`:

```python
INSTALLED_APPS += ['storages']

AWS_STORAGE_BUCKET_NAME = 'your-bucket-name'
AWS_S3_REGION_NAME = 'your-region'
AWS_S3_CUSTOM_DOMAIN = f'{AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com'

STATIC_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/static/'
MEDIA_URL = f'https://{AWS_S3_CUSTOM_DOMAIN}/media/'
STATIC_ROOT = BASE_DIR / 'staticfiles_build'

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
        "OPTIONS": {"location": "media"},
    },
    "staticfiles": {
        "BACKEND": "storages.backends.s3boto3.S3StaticStorage",
        "OPTIONS": {"location": "static"},
    },
}

DEBUG = False
ALLOWED_HOSTS = ['your-ec2-public-ip']
```

> **Important:** every template must reference static files with Django's
> `{% static %}` tag (after `{% load static %}`), never a hardcoded
> `/static/...` path — a hardcoded path always resolves against your own
> domain and will silently 404 in production instead of pointing at S3.

Then:
```bash
python3 manage.py migrate
python3 manage.py seed_properties
python3 manage.py collectstatic --noinput
```

### Part 4 — Gunicorn as a systemd service

`/etc/systemd/system/gunicorn.service`:
```ini
[Unit]
Description=gunicorn for rental chatbot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/rental_chatbot
ExecStart=/home/ubuntu/rental_chatbot/venv/bin/gunicorn --workers 3 --bind unix:/home/ubuntu/rental_chatbot/gunicorn.sock rental_chatbot.wsgi:application

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl start gunicorn
sudo systemctl enable gunicorn
```

> Double-check `WorkingDirectory`, `ExecStart`, and the wsgi module path all
> match your actual folder names exactly — a mismatch here is one of the
> most common deployment failures (`status=203/EXEC`).

### Part 5 — Nginx reverse proxy

`/etc/nginx/sites-available/rental_chatbot`:
```nginx
server {
    listen 80;
    server_name your-ec2-public-ip;

    location / {
        include proxy_params;
        proxy_pass http://unix:/home/ubuntu/rental_chatbot/gunicorn.sock;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/rental_chatbot /etc/nginx/sites-enabled
chmod 711 /home/ubuntu   # lets nginx traverse into the home directory to reach the socket
sudo systemctl restart nginx
```

### Part 6 — Verify

```bash
curl -I http://localhost
```
Expect `200`/`302` (redirect to login), not `502`. Then visit
`http://your-ec2-public-ip/` in a browser.

---

## Database design

**Property** — id, owner (FK → User), title, property_type, purpose,
city, area, price, bedrooms, bathrooms, parking, furnished, amenities
(comma-separated string), description, image, is_available, created_at

**Booking** — id, user (FK), property (FK), visit_date, visit_time,
phone_number, status, created_at

**ChatMessage** — id, user (FK), message, bot_reply, extracted_filters
(JSON), timestamp

---

## API reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/chat/` | POST | Send a natural-language query, get ranked properties + match scores |
| `/api/book/<property_id>/` | POST | Book a visit for a property |
| `/add-property/` | GET/POST | Owner form to list a new property |
| `/my-properties/` | GET | List the logged-in user's own properties |
| `/delete-property/<id>/` | POST | Delete one of the logged-in user's own listings |
| `/bookings/` | GET | View the logged-in user's bookings |

Example `/api/chat/` request:
```json
{ "message": "need 2bhk flat in pune under 20000 near metro" }
```
Response (abridged):
```json
{
  "reply": "Found 3 matching properties. Top pick: '2 BHK Flat Pune' - 100% match.",
  "properties": [
    { "title": "2 BHK Flat Pune", "match_score": 100, "matched": ["City", "Property type", "Budget", "Bedrooms", "Amenity: metro"], "missed": [], "is_suggestion": false }
  ]
}
```

---

## Troubleshooting

- **"no such table" errors** → run `python3 manage.py migrate`.
- **Model changes not reflected in DB** → `python3 manage.py makemigrations chatbot`, then `migrate` again.
- **CSRF errors on chat/booking API calls** → confirm the JS is reading the `csrftoken` cookie and sending it as the `X-CSRFToken` header on every POST.
- **Mic button does nothing** → `SpeechRecognition` requires `https://` or `http://localhost`, and isn't supported in Firefox.
- **CSS/JS not loading in production (styling missing)** → almost always a hardcoded `/static/...` path in a template instead of `{% static %}` — check every template for this.
- **S3 `403 AccessDenied` on a static file** → check, in order: account-level Block Public Access (separate from bucket-level), Object Ownership (should be "Bucket owner enforced"), and that the bucket policy's `Resource` ARN matches your file's actual path (S3 returns `AccessDenied` instead of `404` for missing keys too, to avoid leaking bucket structure).
- **Gunicorn `status=203/EXEC`** → the `WorkingDirectory`/`ExecStart` paths in the systemd service file don't match where your code/venv actually live — verify with `ls -la ~` on the server.
- **Nginx `502 Bad Gateway`** → gunicorn isn't running (`systemctl status gunicorn`), or the socket path in the nginx config doesn't match the one in the gunicorn service file.
- **Nginx `Permission denied (13)` connecting to the socket** → Ubuntu home directories default to `750`; run `chmod 711 /home/ubuntu` so `www-data` can traverse into it.
- **`DisallowedHost` error** → add your EC2 public IP (or domain) to `ALLOWED_HOSTS` in `settings.py`.
- **"Buy" listings never show up in search** → make sure `_extract_purpose()` in `nlp_utils.py` doesn't have a forced default (it should return `None`, not `"Rent"`, when the user didn't mention rent/buy) — this was a real bug fixed during development that silently hid every sale listing.

---

## Roadmap

- Swap rule-based `extract_filters()` for OpenAI/Bedrock for more flexible language understanding
- Email/SMS booking notifications (Amazon SES/SNS)
- Property image gallery (multiple images per listing)
- Owner-side "edit property" (currently add + delete only)
- Move from SQLite to PostgreSQL/RDS if traffic grows beyond a single server
- HTTPS via Let's Encrypt/Certbot






<img width="1363" height="756" alt="Screenshot 2026-07-21 015010" src="https://github.com/user-attachments/assets/4a33954f-601e-4518-bb51-08bbe7029b69" />
<img width="1365" height="767" alt="Screenshot 2026-07-21 015123" src="https://github.com/user-attachments/assets/7c1edb7c-57a1-42bc-a43f-ade3f93c3d6b" />
<img width="1360" height="756" alt="Screenshot 2026-07-21 015001" src="https://github.com/user-attachments/assets/d77061d7-3a82-478f-af12-f229adf1a557" />
<img width="1264" height="710" alt="Screenshot 2026-07-23 225040" src="https://github.com/user-attachments/assets/78446f60-30f9-4e26-9fc6-228175a5ad6a" />
<img width="1359" height="726" alt="Screenshot 2026-07-23 225543" src="https://github.com/user-attachments/assets/c1604f96-2866-46f3-b8e2-8f863d75e1c6" />
<img width="1365" height="752" alt="Screenshot 2026-07-23 221119" src="https://github.com/user-attachments/assets/889e7512-16b4-4cf5-b1f7-a62a90534a71" />
<img width="1365" height="765" alt="Screenshot 2026-07-23 223749" src="https://github.com/user-attachments/assets/fef60e9f-0125-454b-8e5b-810c008fcdca" />
<img width="708" height="460" alt="Screenshot 2026-07-21 013928" src="https://github.com/user-attachments/assets/c879829d-93bf-418d-865c-f8f769492e79" />
<img width="778" height="234" alt="Screenshot 2026-07-21 013943" src="https://github.com/user-attachments/assets/f342d8d5-f601-43f1-b53a-ad3b631a2af7" />
<img width="1365" height="767" alt="Screenshot 2026-07-23 231919" src="https://github.com/user-attachments/assets/be663fd9-46e0-4e60-a06d-81683bbbb0bb" />
<img width="1365" height="767" alt="Screenshot 2026-07-23 223619" src="https://github.com/user-attachments/assets/f8957ee7-b70f-4c56-b5bf-89c2dad5e48c" />
<img width="1363" height="760" alt="Screenshot 2026-07-23 223701" src="https://github.com/user-attachments/assets/6259585a-f7af-4342-8b33-bccf6bcf662d" />
<img width="1365" height="759" alt="Screenshot 2026-07-23 232013" src="https://github.com/user-attachments/assets/ebcc1320-283a-4973-a643-c1088d41088b" />

