"""Runtime model switching without local PaySim artifacts."""
import hashlib
import json

import lightgbm as lgb
import pandas as pd
import pytest

from test_api import database, client, LoggedInClient, PAYLOAD
from app.main import ROOT, create_app
from app.schemas import TransactionIn
from fraud_ml.preprocessing import StreamingPreprocessor
from fraud_ml.lightgbm_scoring import LightGBMScorer


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    config = ROOT / 'ml/config'
    prep = StreamingPreprocessor.load_json(config / 'preprocessor_v1.json')
    frame = pd.DataFrame([
        {'step': i + 1, 'type': kind, 'amount': float(i * 1000)}
        for i in range(40) for kind in ('TRANSFER', 'PAYMENT', 'CASH_IN', 'CASH_OUT', 'DEBIT')
    ])
    labels = ((frame.amount > 15000) & (frame.type == 'TRANSFER')).astype(int)
    model = lgb.train({'objective': 'binary', 'num_threads': 1, 'verbosity': -1,
                       'min_data_in_leaf': 2, 'num_leaves': 5, 'seed': 42},
                      lgb.Dataset(prep.transform(frame), label=labels), num_boost_round=8)
    model_path = tmp_path / 'lightgbm_v1.txt'
    model.save_model(str(model_path))
    # Synthetic metadata isolates transport/persistence from ML evaluation tests.
    artifact = json.loads((config / 'logistic_baseline_v1.json').read_text())
    artifact.pop('model')
    artifact.update(version='paysim-lightgbm-v1', score_semantics='uncalibrated_ranking_score',
                    model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest(),
                    feature_names=list(prep.feature_names_out()),
                    training={'model_type': 'lightgbm.LGBMClassifier'})
    artifact['contracts']['temporal_split_version'] = 'paysim-temporal-split-v1'
    artifact['metrics']['test']['average_precision_pr_auc'] = 0.42
    (tmp_path / 'lightgbm_v1.json').write_text(json.dumps(artifact))
    monkeypatch.setenv('ML_ARTIFACT_DIR', str(tmp_path))
    return LightGBMScorer(tmp_path / 'lightgbm_v1.json', model_path,
                          config / 'preprocessor_v1.json', config / 'temporal_split_v1.json')


def test_model_switch_replay_and_snapshots(database, monkeypatch, artifacts):
    with LoggedInClient(create_app(database)) as baseline:
        old = baseline.post('/api/transactions', json=PAYLOAD).json()
    monkeypatch.setenv('SCORING_MODEL', 'lightgbm')
    payload = {**PAYLOAD, 'transaction_id': 'lightgbm-1', 'amount': '35000.00'}
    with LoggedInClient(create_app(database)) as api:
        assert api.get('/health/ready').json()['model_version'] == 'paysim-lightgbm-v1'
        assert api.post('/api/transactions', json=PAYLOAD).json() == old
        response = api.post('/api/transactions', json=payload)
        assert response.status_code == 201
        saved = response.json()
        expected = artifacts.explain(step=1, transaction_type='TRANSFER', amount='35000.00')
        assert saved['model_score'] == pytest.approx(expected['model_score'], abs=1e-12)
        assert saved['reason_codes'] == expected['explanation']['reason_codes']
        assert saved['explanation'] == expected['explanation']
        assert saved['risk_score'] == expected['risk_score']
        assert saved['decision'] is None and saved['scoring_mode'] == 'lightgbm_runtime'
        metrics = api.get('/api/metrics').json()
        assert metrics['test']['pr_auc'] == 0.42
        assert metrics['model_sha256'] == saved['model_sha256']
        candidates = api.get('/api/review-candidates').json()
        assert candidates['mode'] == 'lightgbm_review_candidates'
        assert candidates['items'] == [saved]
        assert candidates['operational_threshold'] is None
        with api.websocket_connect('/ws/events') as socket:
            assert socket.receive_json()['data']['transactions'] == [saved, old]
        assert api.get('/api/transactions').json() == [saved, old]
        api.app.state.scoring.score = lambda _: pytest.fail('replay rescored')
        assert api.post('/api/transactions', json=payload).json() == saved
    monkeypatch.setenv('SCORING_MODEL', 'baseline')
    with LoggedInClient(create_app(database)) as rollback:
        assert rollback.post('/api/transactions', json=payload).json() == saved
        assert rollback.get('/api/transactions/lightgbm-1').json() == saved


@pytest.mark.parametrize('broken', ['missing', 'hash', 'metadata', 'config'])
def test_runtime_startup_fails_closed(database, monkeypatch, artifacts, tmp_path, broken):
    monkeypatch.setenv('SCORING_MODEL', 'lightgbm')
    if broken == 'missing':
        monkeypatch.setenv('ML_ARTIFACT_DIR', str(tmp_path / 'absent'))
    elif broken == 'hash':
        with (tmp_path / 'lightgbm_v1.txt').open('a') as handle:
            handle.write('\n')
    elif broken == 'metadata':
        artifact = json.loads((tmp_path / 'lightgbm_v1.json').read_text())
        artifact.pop('metrics')
        (tmp_path / 'lightgbm_v1.json').write_text(json.dumps(artifact))
    else:
        monkeypatch.setenv('SCORING_MODEL', 'typo')
    with pytest.raises((ValueError, KeyError)):
        with LoggedInClient(create_app(database)):
            pytest.fail('invalid model configuration started')


def test_legacy_explanation_is_unavailable(client, database):
    score = client.app.state.scoring.score(TransactionIn(**PAYLOAD))
    for key in ('reason_codes', 'risk_score', 'explanation_method'):
        score.pop(key)
    database.save(PAYLOAD, score)
    result = client.get('/api/transactions/test-1').json()
    assert result['reason_codes'] == [] and result['explanation_method'] is None
    assert result['risk_score'] == round(score['model_score'] * 100, 2)
    assert 'reason_codes' not in database.get('test-1')['score_result']
