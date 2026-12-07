"""Integrity/consistency of the current overlay; not a contract truth oracle."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(root=ROOT):
    data = json.loads((root / 'artifact/contract-audit-20260916/CURRENT-DISPOSITIONS.json').read_text(encoding='utf-8'))
    rows = data['rows']
    assert len(rows) == 9 and len({r['path_id'] for r in rows}) == 9
    for group, expected in [('main', {'DIRECT': 1, 'CONDITIONAL': 4, 'UNRESOLVED': 2, 'POLICY_CONTRAST': 1}), ('extension', {'CONDITIONAL': 1})]:
        assert Counter(r['disposition'] for r in rows if r['set'] == group) == expected
        assert data[group + '_counts'] == expected
    assert {r['path_id'] for r in rows if r['disposition'] == 'DIRECT'} == {'P2-10'}
    assert {r['path_id'] for r in rows if r['disposition'] == 'UNRESOLVED'} == {'P9-01', 'P9-02'}
    assert {r['path_id'] for r in rows if r['disposition'] == 'POLICY_CONTRAST'} == {'P3-01'}
    assert data['independent_human_static_review'] is True
    assert data['independent_experimental_replication'] is False
    assert data['new_module_discovery_evaluated'] is False
    assert data['preservation_contrast']['adds_main_path'] is False
    census = list(csv.DictReader((root / 'data/current/boundaries-final.csv').open(encoding='utf-8-sig')))
    old_routing = {r['path_id'] for r in census if r['result_level'] == 'STRICT_LAUNDERING'}
    assert {r['path_id'] for r in rows if r['set'] == 'main'} == old_routing
    for row in rows:
        assert (root / row['runtime']).is_file(), row['runtime']
    review = root / 'review/contract-review-v2-return-20260916/received-review.txt'
    assert hashlib.sha256(review.read_bytes()).hexdigest().upper() == data['raw_return_sha256']
    first = root / 'review/contract-review-return-20260916/received-review.txt'
    assert hashlib.sha256(first.read_bytes()).hexdigest().upper() == '5EED56F443FADCAEEB66892271EBD5046A9EC975E00934E73F054097BC69DC54'
    checked = 0
    for version in ('v1', 'v2'):
        packet = root / ('research-extension/contract-guided-checks/human-review-' + version)
        manifest = json.loads((packet / 'MANIFEST.json').read_text(encoding='utf-8'))
        if version == 'v2':
            assert len(manifest['files']) == 53  # 54 with the manifest itself
        for name, digest in manifest['files'].items():
            assert hashlib.sha256((packet / name).read_bytes()).hexdigest() == digest.lower(), name
            checked += 1
    return {'status': 'PASS', 'routing_records': len(rows), 'main_tiers': data['main_counts'], 'review_input_hashes_checked': checked, 'claim': 'integrity and scope, not normative correctness'}


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
