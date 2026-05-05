from __future__ import annotations

try:
    ENV_VARS
except NameError:
    import os
    ENV_VARS = os.environ

import datetime as dt
from typing import Dict, Iterable, List

import requests

PORTAL_BASE_URL_VENCIDOS = ENV_VARS.get(
    'PORTAL_BASE_URL_VENCIDOS',
    'https://www.portaleducacionalead.com.br/rotinas/pgto/gerar-pix-assincrono-vencidos-new.php',
)
PORTAL_BEARER_TOKEN = ENV_VARS.get('API_TOKEN_GERAR_LEMBRETE', '')
PORTAL_ACTION = ENV_VARS.get('PORTAL_ACTION', 'gerarPix')
PORTAL_TIMEOUT = int(ENV_VARS.get('PORTAL_TIMEOUT', 30))

SCRIPT_UUID_BATCH_FANOUT = ENV_VARS.get('SCRIPT_UUID_BATCH_FANOUT', '')
ASSINCRONO_BATCH_QUEUE = (ENV_VARS.get('ASSINCRONO_BATCH_QUEUE') or 'default').strip() or 'default'
ASSINCRONO_BATCH_SIZE = int(ENV_VARS.get('ASSINCRONO_BATCH_SIZE', 200))

START_OFFSET_DAYS = 30


def _fetch_students_vencidos(start_date: str, end_date: str) -> List[Dict]:
    if not PORTAL_BEARER_TOKEN:
        raise RuntimeError('Configure PORTAL_BEARER_TOKEN')

    response = requests.post(
        PORTAL_BASE_URL_VENCIDOS,
        headers={
            'Authorization': f'Bearer {PORTAL_BEARER_TOKEN}',
            'Content-Type': 'application/json'
        },
        json={'start_date': start_date, 'end_date': end_date, 'acao': PORTAL_ACTION},
        timeout=PORTAL_TIMEOUT,
    )
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict):
        if 'students' in data:
            return data['students']
        if 'alunos' in data:
            return data['alunos']
    if isinstance(data, list):
        return data
    raise RuntimeError('Resposta inesperada do portal.')


def _chunked(items: Iterable, size: int) -> Iterable[list]:
    bucket: list = []
    for item in items:
        bucket.append(item)
        if len(bucket) == size:
            yield bucket
            bucket = []
    if bucket:
        yield bucket


def run(payload: dict) -> dict:
    if not SCRIPT_UUID_BATCH_FANOUT:
        raise RuntimeError('Configure SCRIPT_UUID_BATCH_FANOUT')

    today = dt.date.fromisoformat(payload['today']) if payload.get('today') else dt.date.today()

    if today.weekday() >= 5:
        return {'status': 'skip_weekend', 'today': today.isoformat()}

    custom_start = payload.get('start_date')
    custom_end = payload.get('end_date')

    if custom_start and custom_end:
        start_date = custom_start
        end_date = custom_end
        cycle = {'cycle_name': 'manual', 'start_date': start_date, 'end_date': end_date}
    else:
        start_dt = today - dt.timedelta(days=START_OFFSET_DAYS)
        end_dt = today
        start_date = start_dt.isoformat()
        end_date = end_dt.isoformat()
        cycle = {
            'cycle_name': today.isoformat(),
            'start_date': start_date,
            'end_date': end_date,
        }

    students = _fetch_students_vencidos(start_date, end_date)
    total = len(students)
    if total == 0:
        return {'status': 'no_students', 'cycle': cycle, 'start_date': start_date, 'end_date': end_date}

    dispatches = []
    for index, batch in enumerate(_chunked(students, ASSINCRONO_BATCH_SIZE), start=1):
        batch_payload = {
            'batch_id': f"{today:%Y%m%d}-{index}",
            'students': batch,
            'meta': {
                'reference_date': today.isoformat(),
                'start_date': start_date,
                'end_date': end_date,
                'batch_index': index,
                'batch_size': len(batch),
                'total_students': total,
            },
        }
        job = enqueue_script_job(
            script_uuid=SCRIPT_UUID_BATCH_FANOUT,
            payload=batch_payload,
            queue_name=ASSINCRONO_BATCH_QUEUE,
        )
        dispatches.append({'batch_index': index, 'job': job})

    return {
        'status': 'batches_enqueued',
        'start_date': start_date,
        'end_date': end_date,
        'cycle': cycle,
        'total_students': total,
        'total_batches': len(dispatches),
        'dispatches': dispatches,
    }