CREATE TABLE reports (
 day date PRIMARY KEY, observed timestamptz NOT NULL,
 total bigint NOT NULL, delivered bigint NOT NULL, failed bigint NOT NULL, cancelled bigint NOT NULL
);
