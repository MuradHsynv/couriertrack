CREATE TABLE staff (
 id uuid PRIMARY KEY, login text NOT NULL UNIQUE, password_hash text NOT NULL,
 role text NOT NULL CHECK (role IN ('admin','dispatcher','courier')),
 active boolean NOT NULL, courier_id uuid UNIQUE,
 CHECK ((role='courier') = (courier_id IS NOT NULL))
);
CREATE TABLE staff_sessions (
 digest text PRIMARY KEY, staff_id uuid NOT NULL REFERENCES staff(id) ON DELETE CASCADE,
 expires timestamptz NOT NULL
);
CREATE INDEX sessions_staff ON staff_sessions(staff_id);
CREATE INDEX sessions_expiry ON staff_sessions(expires);
CREATE TABLE login_limits (bucket integer PRIMARY KEY, attempts integer NOT NULL, until timestamptz NOT NULL);
