-- Only database wait categories and counts leave this session.
SET statement_timeout = '55s';
CREATE TEMP TABLE ff_waits (at timestamptz, auth_waiters int, other_waiters int, active_sessions int);
DO $$
BEGIN
  FOR i IN 1..240 LOOP
    PERFORM pg_stat_clear_snapshot();
    INSERT INTO ff_waits SELECT clock_timestamp(),
      count(*) FILTER (WHERE wait_event_type='Lock' AND query ILIKE 'UPDATE repositories SET%'),
      count(*) FILTER (WHERE wait_event_type='Lock' AND query NOT ILIKE 'UPDATE repositories SET%'),
      count(*) FROM pg_stat_activity WHERE datname=current_database() AND state='active' AND pid<>pg_backend_pid();
    PERFORM pg_sleep(0.15);
  END LOOP;
END $$;
SELECT json_agg(row_to_json(w) ORDER BY at) FROM ff_waits w;
