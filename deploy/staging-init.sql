-- Run only on a fresh staging volume. The API never receives the superuser secret.
DO $$
DECLARE
    app_secret text := rtrim(pg_read_file('/run/secrets/app_password'), E'\r\n');
    root_secret text := rtrim(pg_read_file('/run/secrets/root_password'), E'\r\n');
BEGIN
    IF length(app_secret) < 32 OR length(root_secret) < 32 OR app_secret = root_secret THEN
        RAISE EXCEPTION 'Use distinct random database credentials of at least 32 characters';
    END IF;
    EXECUTE format('CREATE ROLE courier_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD %L', app_secret);
END
$$;
CREATE DATABASE couriertrack OWNER courier_app;
