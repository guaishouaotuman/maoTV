#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""gh_put.py — 用 .gh_token 里的 PAT 向 GitHub 仓库写单个文件（Contents API）

用法：python tools/gh_put.py <本地路径> <仓库路径> "<commit message>"
"""
import base64, json, os, sys, urllib.parse, urllib.request, urllib.error

REPO = 'guaishouaotuman/maoTV'
BRANCH = 'main'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def token():
    for p in (os.path.join(ROOT, '.gh_token'), os.path.join(os.getcwd(), '.gh_token')):
        if os.path.exists(p):
            return open(p).read().strip()
    sys.exit('缺少 .gh_token')


def api(path, method='GET', body=None, ref=None):
    url = 'https://api.github.com/repos/%s/contents/%s' % (REPO, urllib.parse.quote(path))
    if ref:
        url += '?ref=' + ref
    req = urllib.request.Request(url, method=method)
    req.add_header('Authorization', 'Bearer ' + token())
    req.add_header('Accept', 'application/vnd.github+json')
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header('Content-Type', 'application/json')
    try:
        with urllib.request.urlopen(req, data, timeout=90) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {'__error': e.code, '__body': e.read().decode()[:300]}


def push(local, repo_path, msg):
    raw = open(local, 'rb').read()
    body = {'message': msg, 'branch': BRANCH,
            'content': base64.b64encode(raw).decode()}
    cur = api(repo_path, ref=BRANCH)
    if isinstance(cur, dict) and cur.get('sha'):
        body['sha'] = cur['sha']
    r = api(repo_path, 'PUT', body)
    if '__error' in r:
        print('FAIL %-46s %s %s' % (repo_path, r['__error'], r['__body'][:160]))
        return False
    print('OK   %-46s %d bytes' % (repo_path, len(raw)))
    return True


if __name__ == '__main__':
    ok = push(sys.argv[1], sys.argv[2], sys.argv[3])
    sys.exit(0 if ok else 1)
