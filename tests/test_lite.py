#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time

from test_client import Client, ROOT, wait_for


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')
    path.chmod(0o600)


def expect_http(client, method, path, code, data=None):
    try:
        client.call(method, path, data)
    except RuntimeError as exc:
        assert f'HTTP {code} ' in str(exc), str(exc)
        return
    raise AssertionError('Expected request rejection')


def seed(c, base):
    receipt = base / 'objects.json'
    if receipt.exists():
        raise RuntimeError('Seed receipt already exists; verify instead of creating duplicates')
    objects = {}
    for name, spec in {
        'static': {'type': 'link', 'url': 'http://fixture:8080/article'},
        'dynamic': {'type': 'link', 'url': 'http://fixture:8080/dynamic'},
        'note': {'type': 'text', 'text': 'Lite synthetic cedarwhale note', 'title': 'Lite note', 'note': 'LITE-A'},
    }.items():
        objects[name] = {'id': c.call('POST', '/api/v1/bookmarks', spec)[1]['id']}
        save(receipt, objects)
    for name in ['image', 'pdf']:
        file = ROOT / 'fixtures' / ('lab.png' if name == 'image' else 'lab.pdf')
        asset = c.upload(file)['assetId']
        bookmark = c.call('POST', '/api/v1/bookmarks', {'type': 'asset', 'assetType': name,
            'assetId': asset, 'fileName': file.name, 'title': 'Lite ' + name})[1]
        objects[name] = {'id': bookmark['id'], 'asset': asset, 'bytes': file.stat().st_size,
                         'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}
        save(receipt, objects)
    c.call('POST', f'/api/v1/bookmarks/{objects["static"]["id"]}/tags', {'tags': [{'tagName': 'lite-fictional'}]})
    listing = c.call('POST', '/api/v1/lists', {'name': 'Lite fictional list', 'icon': '📚'})[1]
    objects['list'] = {'id': listing['id']}
    save(receipt, objects)
    c.call('PUT', f'/api/v1/lists/{listing["id"]}/bookmarks/{objects["note"]["id"]}')
    return {'seed_bookmarks': 5, 'list': True, 'tag': True}


def verify(c, base):
    objects = json.loads((base / 'objects.json').read_text())
    result = {}
    for name in ['static', 'dynamic']:
        ident = objects[name]['id']
        def crawled():
            item = c.call('GET', f'/api/v1/bookmarks/{ident}?includeContent=true')[1]
            return item if item['content'].get('crawlStatus') == 'success' else None
        item = wait_for(crawled, 120)
        content = c.call('GET', f'/api/v1/bookmarks/{ident}/content?format=text')[1]['content']
        assert not item['content'].get('screenshotAssetId')
        if name == 'static':
            assert 'violetcopperstatic' in content
            assert any(t['name'] == 'lite-fictional' for t in item['tags'])
        else:
            assert 'quartzotterdynamic' not in content
        result[name] = {'basic_fetch': True, 'javascript_rendered': False, 'screenshot': False}
    for name in ['image', 'pdf']:
        obj = objects[name]
        blob = c.call('GET', f'/api/v1/assets/{obj["asset"]}')[1]
        assert len(blob) == obj['bytes'] and hashlib.sha256(blob).hexdigest() == obj['sha256']
        result[name] = {'bytes': len(blob), 'sha256_match': True}
    entries = c.call('GET', f'/api/v1/lists/{objects["list"]["id"]}/bookmarks')[1]
    assert any(x['id'] == objects['note']['id'] for x in entries['bookmarks'])
    c2 = Client(int(c.base.rsplit(':', 1)[1]), base / 'credentials.json')
    c2.login()
    route = f'/api/v1/bookmarks/{objects["note"]["id"]}'
    for writer, reader, marker in [(c, c2, 'LITE-SESSION-A'), (c2, c, 'LITE-SESSION-B')]:
        writer.call('PATCH', route, {'note': marker, 'favourited': True})
        assert reader.call('GET', route)[1]['note'] == marker
    anonymous = Client(int(c.base.rsplit(':', 1)[1]))
    for route in ['/api/v1/bookmarks', f'/api/v1/assets/{objects["image"]["asset"]}']:
        expect_http(anonymous, 'GET', route, 401)
    credentials = json.loads((base / 'credentials.json').read_text())
    expect_http(anonymous, 'POST', '/api/auth/sign-up/email', 403,
                {**credentials, 'email': 'denied-lite@example.invalid'})
    try:
        c.call('GET', '/api/v1/bookmarks/search?q=violetcopperstatic')
    except RuntimeError as exc:
        assert 'HTTP 500' in str(exc), str(exc)
    else:
        raise AssertionError('Stable Lite unexpectedly allowed search; review the capability matrix')
    return {'objects': result, 'two_fresh_sessions_bidirectional': True, 'list_preserved': True,
            'anonymous_rejected': True, 'registration_closed': True, 'search_disabled': True, 'unavailable_search_http': 500}


def restored_work(c, base):
    marker = base / 'restored-probe.json'
    if marker.exists():
        raise RuntimeError('Restored work receipt exists')
    start = time.monotonic()
    bookmark = c.call('POST', '/api/v1/bookmarks', {'type': 'link', 'url': 'http://fixture:8080/batch?id=88'})[1]
    save(marker, {'id': bookmark['id']})
    route = f'/api/v1/bookmarks/{bookmark["id"]}/content?format=text'
    wait_for(lambda: 'batchcedar88' in c.call('GET', route)[1]['content'], 90)
    original = Client(18482, ROOT / '.local/lite/credentials.json')
    original.login()
    expect_http(original, 'GET', f'/api/v1/bookmarks/{bookmark["id"]}', 404)
    return {'new_restored_crawl_seconds': round(time.monotonic() - start, 3), 'source_unchanged': True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['seed', 'verify', 'restored-work'])
    parser.add_argument('--instance', choices=['lite', 'lite-restore'], default='lite')
    parser.add_argument('--label', default='functional')
    args = parser.parse_args()
    base = ROOT / '.local' / args.instance
    port = 18482 if args.instance == 'lite' else 18483
    if args.action == 'restored-work' and args.instance != 'lite-restore':
        parser.error('Restored work only runs against the independent restore')
    c = Client(port, base / 'credentials.json')
    wait_for(lambda: c.call('GET', '/api/health')[0] == 200, 60)
    c.login()
    result = {'seed': seed, 'verify': verify, 'restored-work': restored_work}[args.action](c, base)
    event = {'at': datetime.now(timezone.utc).isoformat(), 'instance': args.instance,
             'test': args.action, 'label': args.label, 'result': 'pass', **result}
    with (base / 'test-results.jsonl').open('a') as out:
        out.write(json.dumps(event) + '\n')
    print(json.dumps(event))


if __name__ == '__main__':
    main()
