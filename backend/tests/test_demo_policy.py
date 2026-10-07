import math
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.policy import DemoPolicy
from app.latency import IngestLatency
from test_api import database, client, LoggedInClient, PAYLOAD
from test_runtime_models import artifacts


@pytest.mark.parametrize('review,block', [('nan', ''), ('inf', ''), ('-1', ''),
                                        ('0.5', '0.4'), ('0.5', '0.5'), ('0.5', 'nan'), ('0.5', '2')])
def test_invalid_demo_thresholds_fail_closed(monkeypatch, review, block):
    monkeypatch.setenv('DECISION_POLICY', 'demo')
    monkeypatch.setenv('DEMO_REVIEW_THRESHOLD', review)
    monkeypatch.setenv('DEMO_BLOCK_THRESHOLD', block)
    with pytest.raises(ValueError):
        DemoPolicy()


def test_demo_requires_explicit_threshold_and_valid_mode(monkeypatch):
    monkeypatch.setenv('DECISION_POLICY', 'typo')
    with pytest.raises(ValueError):
        DemoPolicy()
    monkeypatch.setenv('DECISION_POLICY', 'demo')
    monkeypatch.delenv('DEMO_REVIEW_THRESHOLD', raising=False)
    with pytest.raises(KeyError):
        DemoPolicy()


def test_policy_boundaries(monkeypatch):
    monkeypatch.setenv('DECISION_POLICY', 'demo')
    monkeypatch.setenv('DEMO_REVIEW_THRESHOLD', '0.2')
    monkeypatch.setenv('DEMO_BLOCK_THRESHOLD', '0.8')
    policy = DemoPolicy()
    assert policy.apply(math.nextafter(.2, 0))['decision'] == 'APPROVE'
    assert policy.apply(.2)['decision'] == 'REVIEW'
    assert policy.apply(math.nextafter(.8, 0))['decision'] == 'REVIEW'
    assert policy.apply(.8)['decision'] == 'BLOCK_SIMULATED'


@pytest.mark.parametrize('mode', ['baseline', 'lightgbm'])
def test_alert_lifecycle_and_policy_rollback(database, monkeypatch, artifacts, mode):
    monkeypatch.setenv('SCORING_MODEL', mode)
    with LoggedInClient(create_app(database)) as api:
        old = api.post('/api/transactions', json=PAYLOAD).json()
        assert old['decision'] is None
        assert api.get('/api/alerts').json()['items'] == []
    monkeypatch.setenv('DECISION_POLICY', 'demo')
    monkeypatch.setenv('DEMO_REVIEW_THRESHOLD', '0')
    monkeypatch.setenv('DEMO_BLOCK_THRESHOLD', '1')
    tx = {**PAYLOAD, 'transaction_id': 'policy-review'}
    with LoggedInClient(create_app(database)) as api:
        assert api.post('/api/transactions', json=PAYLOAD).json() == old
        saved = api.post('/api/transactions', json=tx).json()
        assert saved['decision'] == 'REVIEW'
        assert saved['decision_policy']['review_threshold'] == 0
        assert api.get('/api/alerts').json()['items'] == [saved]
        assert api.get('/api/alerts/policy-review').json() == saved
        assert api.get('/api/alerts/test-1').status_code == 404
        assert api.get('/api/alerts/missing').status_code == 404
        assert api.get('/api/alerts?limit=101').status_code == 422
        assert api.get('/api/alerts?offset=1').json()['items'] == []
        with api.websocket_connect('/ws/events') as ws:
            assert ws.receive_json()['data']['transactions'][0] == saved
        update = {'request_id': str(uuid4()), 'expected_version': 0,
                  'assigned_to': 'analyst', 'status': 'RESOLVED', 'conclusion': 'FRAUD',
                  'note': 'Synthetic demo acceptance'}
        response = api.put('/api/transactions/policy-review/feedback', json=update)
        assert response.status_code == 200
        assert api.put('/api/transactions/policy-review/feedback', json=update).json() == response.json()
        assert len(api.get('/api/audit?transaction_id=policy-review').json()) == 1
        assert api.get('/api/transactions/policy-review').json() == saved
    monkeypatch.setenv('DECISION_POLICY', 'disabled')
    with LoggedInClient(create_app(database)) as api:
        api.app.state.scoring.score = lambda _: pytest.fail('replayed transaction was rescored')
        assert api.post('/api/transactions', json=tx).json() == saved
        assert api.get('/api/alerts').json()['items'] == [saved]


def test_alerts_auth_and_latency_excludes_replay(client, database):
    with TestClient(create_app(database)) as anonymous:
        assert anonymous.get('/api/alerts').status_code == 401
        assert anonymous.get('/api/alerts/test-1').status_code == 401
    assert client.get('/api/metrics').json()['latency']['sample_count'] == 0
    assert client.post('/api/transactions', json=PAYLOAD).status_code == 201
    metrics = client.get('/api/metrics').json()['latency']
    assert metrics['sample_count'] == 1 and metrics['p95_ms'] > 0
    assert client.post('/api/transactions', json=PAYLOAD).status_code == 200
    assert client.post('/api/transactions', json={**PAYLOAD, 'amount': '-1'}).status_code == 422
    assert client.get('/api/metrics').json()['latency'] == metrics
    client.post('/api/auth/logout')
    client.post('/api/auth/login', json={'username': 'viewer', 'password': 'viewer-password-123'})
    assert client.get('/api/alerts').status_code == 200
    assert client.post('/api/transactions', json=PAYLOAD).status_code == 403


def test_latency_window_and_nearest_rank():
    stats = IngestLatency(capacity=100)
    assert stats.snapshot()['p95_ms'] is None
    for value in range(1, 201):
        stats.observe(value)
    assert stats.snapshot()['sample_count'] == 100
    assert stats.snapshot()['p95_ms'] == 195
