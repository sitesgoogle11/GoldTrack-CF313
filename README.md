# GoldTrack

Gold price tracking, gold calculators and a personal gold portfolio, built for the Egyptian market.

Live 24K / 21K / 18K prices in EGP, three calculators (gold value, budget to grams, profit and loss), a portfolio that values itself against the market, price history charts, price alerts with notifications, market analysis, and a separate admin dashboard.

Flask + SQLAlchemy + vanilla JS + Chart.js. Dark and light themes, responsive from phone to desktop.

## Live demo

**https://goldtrack-two.vercel.app** - the app is running there right now.

It is deployed on Vercel with a Neon Postgres database. The hosted copy has no background worker, so prices are refreshed on demand: any page view or `GET /api/prices` checks the stored price and fetches a new one when it is older than five minutes. Opening the site therefore shows a current price, and the provider is hit at most once per five-minute window no matter how many people are reading. The scheduler described further down runs only when you host it yourself.

## Project idea

Gold is the savings instrument most Egyptian households actually hold, but the numbers people use come from a shop's chalkboard. GoldTrack keeps one honest price: a single service fetches the market, converts it to an EGP gram price, and every card, calculator, chart, portfolio valuation and alert reads from that same stored price. Change the feed and the whole app changes with it.

## Features

- **Live prices** for 24K, 21K and 18K, with the daily change, percentage change, gold pound price, ounce price and the last update time.
- **Gold value calculator**: weight x price, plus optional making charge and fees.
- **Budget calculator**: "How much gold can I buy?" - budget / price, before and after making charges.
- **Profit calculator**: original investment, current value, profit or loss and the return percentage.
- **Portfolio**: add, edit and delete holdings; totals for grams, value, invested and profit; CSV and PDF export.
- **History**: Chart.js chart with Today, 7 days, 1 month, 6 months and 1 year ranges and a karat selector, with high, low, average and change.
- **Alerts**: target price per karat, above or below, with active / triggered / disabled states.
- **Notifications**: alert hits, daily price moves and portfolio changes, inside the dashboard and the bell menu.
- **Analysis**: current, daily, weekly and monthly change, 30-day range, volatility indicator and plain statements. Labelled AI-based market analysis with a not-financial-advice note.
- **Auth**: register, login, logout, forgot and reset password, hashed passwords, protected routes, profile with picture.
- **Admin**: users (search, disable, delete), manual price override when the provider fails, alerts overview, system status and an admin log.
- **API**: a clean REST layer (`/api/...`) that the front end uses for everything; no price logic in JavaScript.

## Technologies

| Layer | Choice |
|---|---|
| Backend | Python 3, Flask 3, Flask-Login, Flask-CORS |
| Database | SQLAlchemy ORM, SQLite by default, PostgreSQL for production |
| Price refresh | On demand on every page or API read (5-minute cache); APScheduler every `UPDATE_MINUTES` when self-hosted |
| Front end | HTML5, CSS3 (custom design system), vanilla JS, Chart.js 4 |
| Reports | ReportLab (portfolio PDF), `csv` (portfolio CSV) |
| Price feed | GoldAPI.io (key) with a keyless fallback (gold-api.com + open.er-api.com) |

## Project structure

```
GoldTrack/
  app.py               application factory, error handlers, CLI commands
  config.py            all configuration, secrets from the environment
  extensions.py        Flask-Login setup
  models/              SQLAlchemy models: users, gold prices, history,
                       portfolio, transactions, alerts, notifications, admin logs
  routes/              server-rendered pages (pages, auth, admin)
  api/                 REST endpoints (prices, calc, portfolio, alerts,
                       notifications, auth, admin)
  services/            business logic: gold price service, alerts, analysis,
                       portfolio maths, exports
  utils/               formatting, validation, security decorators
  tasks/               scheduler and the history backfill utility
  database/schema.sql  reference schema for PostgreSQL
  templates/           Jinja templates, with reusable macros in components/
  static/              CSS design system, JS modules, Chart.js
```

## Installation

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Database setup

SQLite needs nothing:

```bash
cp .env.example .env            # DATABASE_URL=sqlite:///instance/goldtrack.db
python app.py                   # tables are created on first start
```

PostgreSQL:

```bash
createdb goldtrack
export DATABASE_URL="postgresql://user:password@localhost:5432/goldtrack"
python app.py                   # or: psql -d goldtrack -f database/schema.sql
```

## API setup

1. Get a free key at [goldapi.io](https://www.goldapi.io).
2. Put it in `.env` as `GOLD_API_KEY=...`.

No key? Leave it empty. `GOLD_API_PROVIDER=auto` then falls back to the keyless provider: XAU/USD from gold-api.com, converted with the USD/EGP rate from open.er-api.com. Either way the API key never reaches the browser.

## Environment variables

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Flask session signing key. Set a long random value. |
| `DATABASE_URL` | SQLAlchemy URL. SQLite by default, PostgreSQL in production. |
| `GOLD_API_KEY` | GoldAPI.io key (optional with the keyless fallback). |
| `GOLD_API_PROVIDER` | `auto` (default), `goldapi` or `gold-api`. |
| `UPDATE_MINUTES` | Scheduler interval when self-hosted, default 5. |
| `LAZY_REFRESH` | `1` (default) refreshes a stale price on the next page or API read. |
| `LAZY_REFRESH_SECONDS` | How long a stored price is served before a read refreshes it, default 300. |
| `FX_CACHE_SECONDS` | How long the USD/EGP rate is cached, default 3600. |
| `CORS_ORIGINS` | Comma-separated origins allowed to call `/api/*`. |
| `SESSION_COOKIE_SECURE` | Set to `1` behind HTTPS. |

## Running the app

```bash
python app.py                  # http://localhost:5000
# or
flask --app app run --port 5000
# production
gunicorn -w 2 -b 0.0.0.0:8000 "app:create_app()"
```

The front end is served by Flask from `templates/` and `static/`; there is no separate front-end build.

## Creating an admin account

```bash
flask --app app create-admin
```

Or register normally, then promote the account:

```bash
flask --app app create-admin     # same email -> the account is promoted
```

The admin dashboard lives at `/admin`.

## How the gold price system works

`services/gold.py` holds the only code that talks to a provider.

1. `fetch_provider()` tries GoldAPI.io when a key is configured, otherwise the keyless pair (gold-api.com for XAU/USD, open.er-api.com for USD/EGP).
2. The ounce price is converted: `24K gram = ounce USD / 31.1035 x USD/EGP`, then `21K = 24K x 21/24` and `18K = 24K x 18/24`. The gold pound is 8 g of 21K.
3. `save_prices()` stores one row per karat in `gold_prices`, with the change and percentage change against the previous tick, and updates today's row in `historical_prices`.
4. Everything else reads those rows: the price cards, the three calculators, portfolio valuation, the charts, the analysis page and the alert checks.
5. If the provider fails, the last stored price stays in place, the UI shows the feed as unavailable, and an admin can enter a manual 24K price.

To change provider, edit `fetch_provider()` only - nothing else in the app knows where prices come from.

## How prices stay current

There are two paths, and the first one is what keeps the hosted copy live.

**On demand (default, and the only one that works on serverless hosting).** `gold_service.ensure_fresh()` runs on every page view and every `GET /api/prices` (registered as a `before_request` hook in `app.py`). It reads the newest stored tick and does nothing while that tick is younger than `LAZY_REFRESH_SECONDS` (default 300). Older than that, the request fetches one new price, stores it, and every card on the page shows it - so the "Last update" line always describes the price you are looking at. The first visitor after the window waits about half a second; everyone else reads the stored tick. A failed fetch is not retried for a minute, so a provider outage degrades to "serve the last stored price" instead of stalling every page. Set `LAZY_REFRESH=0` to turn this off.

**Scheduled (self-hosted only).** `tasks/scheduler.py` starts an APScheduler background job when the app boots and keeps a long-lived process alive, which a serverless function does not. Every `UPDATE_MINUTES` (default 5) it calls `gold_service.refresh()`. On Vercel the process is gone between requests, so that job never ticks there - hence the on-demand path above. Set `DISABLE_SCHEDULER=1` where you do not want it.

Either path ends in `gold_service.refresh()`, which fetches, stores, then runs `services/alerts.run_checks()`: price alerts, a once-per-12-hours daily-move notification, and a portfolio-change notification. Failures are logged and never crash the process; the next read or tick simply tries again.

Run one refresh by hand with `flask --app app refresh-prices`.

## History backfill

The charts need history on day one. `flask --app app seed-history` pulls real COMEX gold futures daily closes (Yahoo Finance `GC=F`) for the last year, converts them with the live USD/EGP rate, and stores them in `historical_prices`, plus today's intraday ticks. Nothing is simulated.

## Security notes

- Passwords hashed with Werkzeug (PBKDF2), never stored or logged in clear text.
- Sessions are HttpOnly, SameSite=Lax cookies; set `SESSION_COOKIE_SECURE=1` behind HTTPS.
- All database access goes through the ORM, so queries are parameterised.
- Admin routes are guarded server-side (`page_admin_required`, `api_admin_required`), not just hidden in the UI.
- Every input is validated in `utils/validation.py` and errors come back as readable messages.
- Secrets live only in `.env`; `.env` is git-ignored and `.env.example` is committed instead.

## API reference (short)

```
GET  /api/prices                  current prices for all karats
POST /api/prices/refresh          fetch now
GET  /api/history?karat=21&days=7 stored history + stats
GET  /api/analysis?karat=21       analysis payload
POST /api/calc/value              {karat, weight, making_pct, fees}
POST /api/calc/budget             {karat, budget, making_pct}
POST /api/calc/profit             {karat, weight, buy_price, fees}
GET/POST /api/portfolio           list / add holdings
PATCH/DELETE /api/portfolio/<id>  edit / delete
GET  /api/portfolio/export.csv    CSV export
GET  /api/portfolio/export.pdf    PDF export
GET/POST /api/alerts              list / create
PATCH/DELETE /api/alerts/<id>     toggle / delete
GET  /api/notifications           latest notifications
POST /api/notifications/read      mark read
POST /api/auth/register|login|logout
GET  /api/auth/me
GET  /api/admin/stats|users|alerts
POST /api/admin/prices            manual 24K price
POST /api/admin/users/<id>/toggle disable / enable
DELETE /api/admin/users/<id>
```

## Known limitations

- Forgot-password needs an SMTP setup to email the reset link; without one the link is shown in the UI and written to the server log (fine for a demo, not for production).
- The keyless provider converts a USD ounce price with the current USD/EGP rate, so it is a market reference, not a shop quote.
- The scheduler runs inside the web process. With several workers, move it to a single dedicated worker or a cron job calling `flask --app app refresh-prices`. The on-demand refresh needs none of that, but on a host that runs several separate instances at once, each instance can fetch once per window.
