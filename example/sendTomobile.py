"""Consulta a collection do DATASTORE e dispara a campanha AppXP."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import requests

APPXP_DEFAULT_URL = "https://sandbox.appxp.com.br/api/campaigns/trigger"
APPXP_DEFAULT_CAMPAIGN = "Disparo do Sistema Financeiro"
DEFAULT_COLLECTION = "lembrete_fasul"
DEFAULT_FETCH_LIMIT = 1000


def _extrair_contexto(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, dict):
        interno = payload.get('payload')
        if isinstance(interno, dict):
            return interno
        return payload
    return {}


def _listar_documentos(collection: str, batch_limit: int) -> List[Dict[str, Any]]:
    documentos: List[Dict[str, Any]] = []
    batch_size = max(batch_limit, 1)
    offset = 0

    while True:
        lote = DATASTORE.query(collection, limit=batch_size, offset=offset)
        if not lote:
            break
        documentos.extend(lote)
        if len(lote) < batch_size:
            break
        offset += len(lote)

    return documentos


def _post_appxp(payload_json: Dict[str, Any], url: str, api_key: str) -> Dict[str, Any]:
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-API-KEY': api_key,
    }
    response = requests.post(url, headers=headers, json=payload_json, timeout=120)
    try:
        body = response.json()
    except ValueError:
        body = response.text
    resultado = {
        'status_code': response.status_code,
        'body': body,
    }
    response.raise_for_status()
    return resultado


def _safe_int(value: Any, fallback: int) -> int:
    try:
        parsed = int(value)
        return parsed if parsed > 0 else fallback
    except (TypeError, ValueError):
        return fallback


def run(payload):
    contexto = _extrair_contexto(payload)
    collection = contexto.get('collection') or ENV_VARS.get('APPXP_DATASTORE_COLLECTION', DEFAULT_COLLECTION)
    fetch_limit = _safe_int(contexto.get('limit') or ENV_VARS.get('APPXP_DATASTORE_LIMIT'), DEFAULT_FETCH_LIMIT)
    campaign_name = contexto.get('campaign_name') or ENV_VARS.get('APPXP_TRIGGER_CAMPAIGN', APPXP_DEFAULT_CAMPAIGN)
    api_url = contexto.get('trigger_url') or ENV_VARS.get('APPXP_TRIGGER_URL', APPXP_DEFAULT_URL)
    api_key = contexto.get('trigger_api_key') or ENV_VARS.get('APPXP_TRIGGER_API_KEY')

    if not api_key:
        raise RuntimeError('Informe trigger_api_key no payload ou configure APPXP_TRIGGER_API_KEY.')

    documentos = _listar_documentos(collection, fetch_limit)
    notificacoes = []
    for doc in documentos:
        dados = doc.get('data')
        if isinstance(dados, dict) and dados:
            notificacoes.append(dados)
    if not notificacoes:
        raise RuntimeError(f'Nenhum registro encontrado na collection {collection}.')

    payload_appxp = {
        'campaign_name': campaign_name,
        'notifications': notificacoes,
    }

    print('--- PAYLOAD ENVIADO AO APPXP ---')
    print(json.dumps(payload_appxp, ensure_ascii=False))

    try:
        resultado = _post_appxp(payload_appxp, api_url, api_key)
    except requests.exceptions.HTTPError as exc:
        detalhes = getattr(exc.response, 'text', str(exc)) if exc.response else str(exc)
        print('--- ERRO HTTP APPXP ---')
        print(detalhes)
        raise RuntimeError(f'AppXP retornou erro HTTP: {exc}') from exc

    print('--- RESPOSTA DO APPXP ---')
    print(resultado['body'])

    # Apaga todos os documentos obtidos na collection após o envio
    chaves_processadas = []
    for doc in documentos:
        key = doc.get('key')
        if key:
            chaves_processadas.append(key)

    for key in dict.fromkeys(chaves_processadas):
        DATASTORE.delete(collection, key)

    return {
        'status': 'ok',
        'total_notificacoes': len(notificacoes),
        'resposta_appxp': resultado['body'],
        'status_code': resultado['status_code'],
    }
