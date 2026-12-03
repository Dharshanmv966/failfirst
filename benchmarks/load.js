import http from 'k6/http';
import exec from 'k6/execution';
import {check} from 'k6';
import crypto from 'k6/crypto';

const cfg = JSON.parse(open('./config.json'));
const scenario = __ENV.SCENARIO;
export const options = {
  scenarios: {workload: cfg[scenario]},
  summaryTrendStats: ['med', 'p(95)', 'p(99)', 'max'],
  thresholds: {http_req_failed: ['rate==0'], checks: ['rate==1']},
};
const headers = {Authorization: 'Bearer ' + __ENV.FF_TOKEN};
const size = scenario === 'large' ? Number(__ENV.SUITE_SIZE) : cfg.small_tests;
const outcomes = {};
for (let i = 0; i < size; i++) {
  outcomes['tests/test_package.py::test_requirement[' + i + ']'] = i ? 'passed' : 'failed';
}
const body = {
  commit_sha: __ENV.SHA,
  ci_run_id: 'placeholder',
  report: {complete: true, collected: size, original_first: size, prioritized_first: 1},
  outcomes,
};

export default function () {
  const base = __ENV.BASE;
  if (scenario === 'download') {
    const r = http.get(base + '/snapshots/' + __ENV.SHA, {headers, responseType: 'binary', timeout: '5s'});
    check(r, {'correct snapshot bytes': x => x.status === 200 && crypto.sha256(x.body, 'hex') === __ENV.GZIP_HASH});
  } else if (scenario === 'stats') {
    const r = http.get(base + '/stats', {headers, timeout: '5s'});
    check(r, {'stats': x => x.status === 200 && x.json('runs') >= 1});
  } else {
    const id = scenario === 'duplicate' ? __ENV.DUPLICATE_ID :
      __ENV.PREFIX + '-' + scenario + '-' + exec.scenario.iterationInTest;
    body.ci_run_id = id;
    const r = http.post(base + '/runs', JSON.stringify(body), {
      headers: {...headers, 'Content-Type': 'application/json', 'Idempotency-Key': id}, timeout: '10s',
    });
    check(r, {'stable receipt': x => x.status === 200 && (scenario === 'duplicate' ?
      x.json('run_id') === __ENV.RECEIPT : !!x.json('run_id'))});
  }
}
