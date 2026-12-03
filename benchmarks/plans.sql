-- Private temporary copy of the measured workload. Rollback discards the comparison.
BEGIN;
SET LOCAL statement_timeout = '30s';
CREATE TEMP TABLE ff_plan AS SELECT * FROM runs;
ANALYZE ff_plan;
SELECT repo AS sample_repo, commit_sha AS sample_sha, ci_run_id AS sample_run, delivery_key AS sample_key
FROM ff_plan WHERE repo = 'example/bench' ORDER BY id LIMIT 1 \gset
CREATE TEMP TABLE ff_queries (name text, statement text);
INSERT INTO ff_queries VALUES
 ('retry_key', format('SELECT id,digest FROM ff_plan WHERE repo=%L AND delivery_key=%L', :'sample_repo', :'sample_key')),
 ('ci_identity', format('SELECT id,digest FROM ff_plan WHERE repo=%L AND commit_sha=%L AND ci_run_id=%L', :'sample_repo', :'sample_sha', :'sample_run')),
 ('retry_lookup', format('SELECT id,digest,delivery_key FROM ff_plan WHERE repo=%L AND (delivery_key=%L OR (commit_sha=%L AND ci_run_id=%L))', :'sample_repo', :'sample_key', :'sample_sha', :'sample_run')),
 ('repo_stats', format('SELECT count(*),count(original_first),avg(original_first),avg(prioritized_first) FROM ff_plan WHERE repo=%L', :'sample_repo'));
CREATE FUNCTION pg_temp.plan(q text) RETURNS json LANGUAGE plpgsql AS $$
DECLARE result json;
BEGIN
  EXECUTE 'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' || q INTO result;
  RETURN result;
END $$;
CREATE TEMP TABLE ff_results AS SELECT name, pg_temp.plan(statement) AS before FROM ff_queries;
CREATE UNIQUE INDEX ff_key ON ff_plan(repo, delivery_key);
CREATE UNIQUE INDEX ff_identity ON ff_plan(repo, commit_sha, ci_run_id);
CREATE INDEX ff_stats ON ff_plan(repo, original_first, prioritized_first);
ANALYZE ff_plan;
SELECT json_build_object('rows', (SELECT count(*) FROM ff_plan), 'postgres', version(),
   'queries', json_object_agg(q.name, json_build_object('before',r.before,'after',pg_temp.plan(q.statement))))
FROM ff_queries q JOIN ff_results r USING (name);
ROLLBACK;
