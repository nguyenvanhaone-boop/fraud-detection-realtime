CREATE TABLE app_users (
    username varchar(80) PRIMARY KEY,
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('viewer', 'analyst')),
    active boolean NOT NULL DEFAULT true
);
CREATE TABLE auth_sessions (
    token_hash char(64) PRIMARY KEY,
    username varchar(80) NOT NULL REFERENCES app_users(username),
    expires_at timestamptz NOT NULL
);
CREATE INDEX auth_sessions_expiry_idx ON auth_sessions (expires_at);
CREATE TABLE login_attempts (
    bucket char(64) PRIMARY KEY,
    attempts integer NOT NULL,
    window_start timestamptz NOT NULL
);
ALTER TABLE audit_logs ADD COLUMN actor_verified boolean NOT NULL DEFAULT false;
