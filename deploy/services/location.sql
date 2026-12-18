CREATE TABLE courier_shifts (
 id uuid PRIMARY KEY, courier_id uuid UNIQUE NOT NULL, session_digest text NOT NULL,
 started_at timestamptz NOT NULL, sampled_at timestamptz, latitude double precision,
 longitude double precision, accuracy double precision,
 CHECK (latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)
);
