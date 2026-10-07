"""Bounded live demo acceptance. Run inside the API container via demo-service.sh.

Leaves 60 synthetic transactions and one explicitly simulated analyst review.
Creates a temporary analyst, then disables it and revokes its sessions.
Never prints credentials. Measures HTTP round trips separately from WS delivery.
"""
import json
import math
import os
import secrets
import time
from collections import Counter
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from urllib.request import HTTPCookieProcessor, Request, build_opener
from uuid import uuid4

from websockets.sync.client import connect
from app.auth import AuthStore, COOKIE
from app.database import Database

BASE = "http://127.0.0.1:8000"
db = Database({"host": os.environ["PGHOST"], "dbname": os.environ["PGDATABASE"],
               "user": os.environ["PGUSER"], "password": os.environ["PGPASSWORD"]})
run_id = "acceptance-" + secrets.token_hex(6)
password = secrets.token_urlsafe(32)
jar = CookieJar()
opener = build_opener(HTTPCookieProcessor(jar))


def call(path, payload=None, method=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = Request(BASE + path, data=data, method=method,
                      headers={"Content-Type": "application/json", "X-Requested-With": "FraudShield"})
    with opener.open(request, timeout=20) as response:
        return response.status, json.load(response)


def percentile(values, q):
    return sorted(values)[math.ceil(len(values) * q) - 1]


def main():
    AuthStore(db).create_user(run_id, password, "analyst")
    try:
        assert call('/api/auth/login', {'username': run_id, 'password': password})[0] == 200
        metrics = call('/api/metrics')[1]
        assert metrics['model_version'] == 'paysim-lightgbm-v1'
        assert metrics['decision_policy']['mode'] == 'demo'
        before = call('/api/dashboard')[1]['total']
        samples, saved, decisions = [], [], Counter()
        # Fixed synthetic scenarios exercise the demo, never estimate model quality.
        scenarios = [('PAYMENT', '100.00'), ('TRANSFER', '100.00'), ('CASH_OUT', '10000000.00')]
        for index in range(60):
            kind, amount = scenarios[index % len(scenarios)]
            payload = {'transaction_id': f'{run_id}-{index:03}', 'step': 350, 'type': kind, 'amount': amount}
            start = time.perf_counter()
            status, result = call('/api/transactions', payload)
            samples.append((time.perf_counter() - start) * 1000)
            assert status == 201 and result['transaction'] == payload
            assert result['explanation_method'] == 'lightgbm_tree_shap'
            decisions[result['decision']] += 1
            saved.append(result)
        assert set(decisions) == {'APPROVE', 'REVIEW', 'BLOCK_SIMULATED'}, decisions
        for result in saved:
            status, replay = call('/api/transactions', result['transaction'])
            assert status == 200 and replay == result
        assert call('/api/dashboard')[1]['total'] == before + 60
        alerts = call('/api/alerts')[1]['items']
        expected = {r['transaction']['transaction_id'] for r in saved if r['decision'] != 'APPROVE'}
        assert expected <= {r['transaction']['transaction_id'] for r in alerts}
        target = saved[1]['transaction']['transaction_id']
        update = {'request_id': str(uuid4()), 'expected_version': 0, 'assigned_to': run_id,
                  'status': 'RESOLVED', 'conclusion': 'FRAUD',
                  'note': 'Synthetic acceptance scenario only; not a real fraud label.'}
        status, review = call(f'/api/transactions/{target}/feedback', update, 'PUT')
        assert status == 200 and review['version'] == 1
        assert call(f'/api/transactions/{target}/feedback', update, 'PUT')[1] == review
        assert len(call(f'/api/audit?transaction_id={target}')[1]) == 1
        cookie = next(c.value for c in jar if c.name == COOKIE)
        start = time.perf_counter()
        with connect('ws://127.0.0.1:8000/ws/events', additional_headers={'Cookie': f'{COOKIE}={cookie}'},
                     open_timeout=10) as ws:
            snapshot = json.loads(ws.recv(timeout=10))
        reconnect_ms = (time.perf_counter() - start) * 1000
        assert snapshot['data']['total'] == before + 60
        assert saved[-1] in snapshot['data']['transactions']
        print(json.dumps({
            'status': 'complete', 'run_id': run_id, 'utc': datetime.now(timezone.utc).isoformat(),
            'created': 60, 'replayed': 60, 'decisions': dict(decisions), 'audit_entries': 1,
            'model_sha256': metrics['model_sha256'], 'policy': metrics['decision_policy'],
            'http_ingest': {'samples': len(samples), 'p50_ms': percentile(samples, .5),
                            'p95_ms': percentile(samples, .95), 'max_ms': max(samples),
                            'scope': 'sequential HTTP over container loopback; auth, scoring, DB; includes first request'},
            'websocket_reconnect_snapshot_ms': reconnect_ms,
            'server_ingest': call('/api/metrics')[1]['latency'],
        }, indent=2))
    finally:
        with db.connect() as conn:
            conn.execute('DELETE FROM auth_sessions WHERE username = %s', (run_id,))
            conn.execute('UPDATE app_users SET active = false WHERE username = %s', (run_id,))


if __name__ == '__main__':
    main()
