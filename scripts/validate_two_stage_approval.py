#!/usr/bin/env python3
"""Fail-closed validator for artifact-bound two-stage owner approval packets."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
SHA = re.compile(r"^[0-9a-f]{40,64}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}T.*$")
def valid_timestamp(value):
    if not DATE.match(str(value or '')):
        return False
    try:
        datetime.fromisoformat(str(value).replace('Z', '+00:00'))
        return True
    except ValueError:
        return False

def validate(p):
    e=[]
    if p.get('protocol_version') != '1.0': e.append('protocol_version must be 1.0')
    if not str(p.get('change_id') or '').strip(): e.append('change_id required')
    s1=p.get('stage1_change_approval') or {}; b=p.get('bake') or {}; s2=p.get('stage2_outcome_acceptance') or {}
    if s1.get('decision') != 'APPROVE_CHANGE': e.append('Stage 1 decision must APPROVE_CHANGE')
    if not s1.get('owner'): e.append('Stage 1 owner required')
    if not valid_timestamp(s1.get('timestamp')): e.append('Stage 1 timestamp must be valid ISO-8601')
    a=str(s1.get('approved_artifact_sha') or '').lower()
    if not SHA.match(a): e.append('Stage 1 approved artifact SHA must be full git SHA')
    z=str(b.get('application_sha') or '').lower()
    if not SHA.match(z): e.append('bake application SHA must be full git SHA')
    if z != a: e.append('baked SHA must equal Stage 1 approved SHA')
    for k in ('build_id','environment','visitor_query','visitor_route','evidence_ref'):
        if not str(b.get(k) or '').strip(): e.append('bake.%s required' % k)
    for k in ('registry_source_sha','projection_sha'):
        v=str(b.get(k) or '').lower()
        if v and not SHA.match(v): e.append('bake.%s must be full SHA' % k)
    if s2.get('decision') != 'ACCEPT_OUTCOME': e.append('Stage 2 decision must ACCEPT_OUTCOME')
    if not s2.get('owner'): e.append('Stage 2 owner required')
    if not valid_timestamp(s2.get('timestamp')): e.append('Stage 2 timestamp must be valid ISO-8601')
    if s2.get('accepted_application_sha') != z: e.append('Stage 2 SHA must match baked SHA')
    if s2.get('accepted_build_id') != b.get('build_id'): e.append('Stage 2 build ID must match bake')
    if s2.get('accepted_evidence_ref') != b.get('evidence_ref'): e.append('Stage 2 evidence must match bake')
    for packet_field, bake_field in (
        ('accepted_environment', 'environment'),
        ('accepted_visitor_query', 'visitor_query'),
        ('accepted_visitor_route', 'visitor_route'),
        ('accepted_registry_source_sha', 'registry_source_sha'),
        ('accepted_projection_sha', 'projection_sha'),
    ):
        if s2.get(packet_field) != b.get(bake_field):
            e.append('Stage 2 %s must match bake.%s' % (packet_field, bake_field))
    if not str(s2.get('outcome_notes') or '').strip(): e.append('Stage 2 outcome notes required')
    return e
def main():
    if len(sys.argv)!=2: print('Usage: validate_two_stage_approval.py packet.json'); return 2
    try: p=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    except (OSError,json.JSONDecodeError) as x: print('APPROVAL HOLD: %s' % x); return 1
    if not isinstance(p,dict): print('APPROVAL HOLD: packet must be object'); return 1
    e=validate(p)
    if e: print('TWO-STAGE APPROVAL HOLD:\n- '+'\n- '.join(e)); return 1
    print('TWO-STAGE APPROVAL EVIDENCE PASS; independent review, CI, registry and release gates remain separate'); return 0
if __name__=='__main__': raise SystemExit(main())
