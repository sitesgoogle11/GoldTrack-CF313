-- GoldTrack schema (PostgreSQL reference; SQLAlchemy creates the same tables
-- automatically on first start, for SQLite or PostgreSQL).

CREATE TABLE users (
    id              SERIAL PRIMARY KEY,
    name            VARCHAR(80)  NOT NULL,
    email           VARCHAR(160) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    avatar          VARCHAR(255),
    is_admin        BOOLEAN NOT NULL DEFAULT FALSE,
    is_active_user  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE gold_prices (
    id                 SERIAL PRIMARY KEY,
    karat              INTEGER NOT NULL,
    price_per_gram     DOUBLE PRECISION NOT NULL,
    change             DOUBLE PRECISION DEFAULT 0,
    percentage_change  DOUBLE PRECISION DEFAULT 0,
    source             VARCHAR(20) DEFAULT 'api',
    updated_at         TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_gold_prices_karat_time ON gold_prices (karat, updated_at);

CREATE TABLE historical_prices (
    id              SERIAL PRIMARY KEY,
    karat           INTEGER NOT NULL,
    price_per_gram  DOUBLE PRECISION NOT NULL,
    date            DATE NOT NULL,
    source          VARCHAR(20) DEFAULT 'backfill',
    CONSTRAINT uq_hist_karat_date UNIQUE (karat, date)
);

CREATE TABLE portfolio (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    karat           INTEGER NOT NULL,
    weight          DOUBLE PRECISION NOT NULL,
    purchase_price  DOUBLE PRECISION NOT NULL,
    purchase_date   DATE,
    fees            DOUBLE PRECISION DEFAULT 0,
    note            VARCHAR(120),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_portfolio_user ON portfolio (user_id);

CREATE TABLE alerts (
    id            SERIAL PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    karat         INTEGER NOT NULL,
    target_price  DOUBLE PRECISION NOT NULL,
    condition     VARCHAR(10) NOT NULL,
    status        VARCHAR(12) NOT NULL DEFAULT 'active',
    created_at    TIMESTAMP NOT NULL DEFAULT NOW(),
    triggered_at  TIMESTAMP
);
CREATE INDEX ix_alerts_user ON alerts (user_id);

CREATE TABLE notifications (
    id          SERIAL PRIMARY KEY,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       VARCHAR(140) NOT NULL,
    message     VARCHAR(320) NOT NULL,
    kind        VARCHAR(20) DEFAULT 'info',
    is_read     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_notifications_user ON notifications (user_id);

CREATE TABLE transactions (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind            VARCHAR(20) NOT NULL,
    karat           INTEGER,
    weight          DOUBLE PRECISION,
    price_per_gram  DOUBLE PRECISION,
    total           DOUBLE PRECISION,
    note            VARCHAR(160),
    created_at      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE admin_logs (
    id          SERIAL PRIMARY KEY,
    admin_id    INTEGER REFERENCES users(id) ON DELETE SET NULL,
    action      VARCHAR(120) NOT NULL,
    target      VARCHAR(160),
    created_at  TIMESTAMP NOT NULL DEFAULT NOW()
);
