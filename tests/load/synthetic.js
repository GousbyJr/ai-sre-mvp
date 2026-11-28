import http from 'k6/http';
import { check, sleep } from 'k6';

// Local synthetic target only. Run the Python fixture before starting k6.
export const options = { stages: [{ duration: '10s', target: 1 }, { duration: '20s', target: 20 }, { duration: '10s', target: 1 }] };
export default function () {
  const mode = __ENV.MODE || 'normal';
  const response = http.get(`http://127.0.0.1:8765/?mode=${encodeURIComponent(mode)}`);
  check(response, { 'response received': (r) => r.status > 0 });
  sleep(0.1);
}
