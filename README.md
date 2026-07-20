# AI Rental & Property Chatbot — Django + SQLite

A working prototype of the chatbot from your project doc: users describe what
they want in plain language (typed or spoken), the bot extracts filters,
scores every property by **match %**, and offers **suggestions** when there's
no exact match.

## What's included

- Django project (`rental_chatbot`) + app (`chatbot`)
- SQLite database (Django's default, zero setup)
- Models: `Property`, `Booking`, `ChatMessage`
- Rule-based NLP extraction (`chatbot/nlp_utils.py`) — no external API key
  needed, works offline, tolerates messy grammar
- Match-score engine — ranks properties by % of the user's stated criteria
  that each listing satisfies, plus relaxed-criteria suggestions when there
  are no strong matches
- Voice input/output using the browser's built-in Web Speech API — no extra
  backend work required
- A seed command with 8 sample properties across 3 cities

## 1. Set up the environment

```bash
python3 -m venv venv
source venv/bin/activate      # venv\Scripts\activate on Windows
pip install -r requirements.txt
```

## 2. Create the database

The project already ships with everything needed — SQLite is Django's
default `DATABASES` setting, so there's no server to install.

```bash
python3 manage.py migrate
```

This creates `db.sqlite3` in the project root with all tables (users,
properties, bookings, chat history).

## 3. Load sample properties

```bash
python3 manage.py seed_properties
```

This creates a demo owner (`demo_owner` / `demopass123`) and 8 sample
listings across Mumbai, Pune, and Bangalore so you have something to query
immediately.

## 4. Create an admin account (optional but useful)

```bash
python3 manage.py createsuperuser
```

Log in at `/admin/` to add real properties, edit listings, or view bookings
through Django's built-in admin UI — you get this for free, no extra code.

## 5. Run the server

```bash
python3 manage.py runserver
```

Visit `http://127.0.0.1:8000/`. You'll be redirected to `/login/` — register
a new account, or log in as `demo_owner`.

## 6. Try it

Type or click the mic button and say something like:

> "need 2bhk flat in pune under 20000 near metro"

The bot will show ranked property cards, each with a **match score badge**
(e.g. "100% match", "83% match"). If nothing scores above 50%, it relaxes
the budget/bedroom constraints and labels the results "(suggestion)" instead
of silently failing.

Click **Book visit** on any card to open the booking modal, pick a date/time,
and confirm — this is stored in the `Booking` table and shows up under
**My bookings**.

## How the pieces fit together

### NLP extraction — `chatbot/nlp_utils.py`

`extract_filters(text, known_cities)` runs a series of regex/keyword passes
over the raw message and returns only the fields the user actually
mentioned:

| Field | How it's detected |
|---|---|
| `city` | matched against distinct cities already in your `Property` table |
| `property_type` | keywords: pg, room, flat, apartment, house, villa, bhk |
| `purpose` | rent vs buy keywords |
| `budget` | numbers near trigger words (under/below/budget/around), handles `15000`, `15k`, `20 lakh` |
| `bedrooms` | `\d+\s*bhk` or `\d+\s*bedroom` |
| `furnished` | furnished / semi furnished / unfurnished |
| `amenities` | keyword list: metro, hospital, college, gym, lift, wifi, etc. |

Because it's regex-based rather than a strict grammar, "i need a 2bhk in
pune under 20k" and "need 2 bhk pune budget 20000" both parse the same way.

**Swapping in a real LLM later:** replace the body of `extract_filters()`
with an OpenAI/Bedrock call that returns the same dict shape
(`{"city": ..., "budget": ..., ...}`). Nothing else in the app needs to
change — the view and scoring logic only care about the dict, not how it
was produced.

### Match scoring — `score_property()` in `nlp_utils.py`

For each property, only the criteria the **user actually mentioned** count
toward the score — so a user who didn't mention furnishing never gets
penalized for a property's furnishing status. Score = matched criteria ÷
total criteria mentioned × 100.

### Suggestions — `rank_properties()`

If fewer than 3 properties score ≥ 50%, the function re-runs scoring with
relaxed filters (budget +20%, bedroom constraint dropped) and returns those
as `is_suggestion: True` results, so the bot always has something useful to
say instead of "no results found."

### Voice — `chatbot/static/chatbot/js/chat.js`

Two independent browser APIs, no backend involvement:

- **Speech-to-text**: `SpeechRecognition` (Chrome/Edge) transcribes the mic
  input and automatically sends it as a chat message.
- **Text-to-speech**: `speechSynthesis` reads the bot's reply aloud after
  every response.

Voice is optional — typing always works, and the mic button disables itself
with a message if the browser doesn't support `SpeechRecognition` (e.g.
Firefox).

## Project layout

```
rental_chatbot/
├── manage.py
├── requirements.txt
├── db.sqlite3                  (created after migrate)
├── rental_chatbot/              project settings, root urls
├── chatbot/
│   ├── models.py                Property, Booking, ChatMessage
│   ├── nlp_utils.py             extraction + match scoring
│   ├── views.py                 chat_api, book_property, auth views
│   ├── urls.py
│   ├── admin.py
│   ├── management/commands/seed_properties.py
│   ├── templates/chatbot/       chat.html, login.html, register.html, bookings.html
│   └── static/chatbot/          style.css, chat.js
```

## Common problems and how to avoid them

- **"no such table" errors** → you skipped `python3 manage.py migrate`.
  Always run migrate right after `makemigrations` or after pulling new
  model changes.
- **Changed a model but the database didn't update** → run
  `python3 manage.py makemigrations chatbot` then `migrate` again. Django
  won't auto-detect model changes without this step.
- **CSRF errors on the chat/booking API** → the JS reads the `csrftoken`
  cookie and sends it as `X-CSRFToken`. If you add new POST endpoints, copy
  that same pattern (`getCookie('csrftoken')` + header) rather than
  disabling CSRF protection.
- **Mic button does nothing** → `SpeechRecognition` only works over
  `https://` or `http://localhost` in Chrome/Edge, and isn't supported in
  Firefox at all. Test with `manage.py runserver` on `localhost`, not a raw
  IP, if the mic seems unresponsive.
- **New properties don't show up in search** → make sure `is_available=True`
  on the property (the chat API filters on this) and that the owner saved a
  `city` value matching how users are likely to type it — extraction matches
  against exact city strings already in the database.
- **Static files (CSS/JS) not loading in production** → `DEBUG=True` serves
  static files automatically for development. For production you'll need
  `python3 manage.py collectstatic` and a real web server (nginx, etc.)
  in front of Django — not needed for local development.

## Next steps to extend this

- Add owner-facing "add property" form (currently only via `/admin/`)
- Swap the rule-based `extract_filters()` for OpenAI/Bedrock for more
  flexible language understanding
- Add SMS/email notifications (Django has `django.core.mail`; SNS/SES
  integration would replace that backend)
- Add image upload UI for owners (the `Property.image` field already
  supports it — needs `Pillow` installed: `pip install Pillow`)
