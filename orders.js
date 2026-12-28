import http from 'k6/http';
import { check } from 'k6';
const BASE = __ENV.BASE || 'http://localhost:8000';
export const options = { scenarios: { o: { executor: 'shared-iterations', vus: Number(__ENV.USERS || 10), iterations: Number(__ENV.ORDERS || 100), maxDuration: '6h' } } };
export default function () {
  check(http.get(BASE + '/api/products'), { 'list ok': r => r.status === 200 });
  const cart = {}; cart[1 + Math.floor(Math.random() * 100)] = 1;
  check(http.post(BASE + '/api/orders', JSON.stringify({ cart, name: 'Load Test', phone: '9999999999', address: 'Test address' }),
    { headers: { 'Content-Type': 'application/json' } }), { 'order placed': r => r.status === 200 });
}
