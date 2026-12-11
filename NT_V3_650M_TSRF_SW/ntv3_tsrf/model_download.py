"""Explicit, authenticated downloads for the two pinned model sources."""

import hashlib
import json
from http.client import HTTPException
import os
import re
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .artifact_manifest import artifact_path
from .common import read_json, write_json
from .model_install import BUFFER_SIZE, _check, _publish, _regular

_API = 'https://api.github.com'
_STORAGE = {'release-assets.githubusercontent.com', 'objects.githubusercontent.com'}


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, file, code, message, headers, next_url):
        return None


def _credential():
    for name in ('GH_TOKEN', 'GITHUB_TOKEN'):
        value = os.environ.get(name, '').strip()
        if value:
            return value
    try:
        result = subprocess.run(['gh', 'auth', 'token', '--hostname', 'github.com'],
                                capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise RuntimeError('GitHub authorization is unavailable. Sign in with gh auth login before RF download.') from None
    value = result.stdout.strip()
    if result.returncode or not value:
        raise RuntimeError('GitHub authorization is unavailable. Sign in with gh auth login before RF download.')
    return value


def _safe_storage(location):
    url = urlsplit(location)
    if (url.scheme != 'https' or url.hostname not in _STORAGE or url.username or url.password
            or url.port not in (None, 443)):
        raise ValueError('Invalid GitHub asset storage redirect')
    return location


def _etag_fingerprint(headers):
    tag = headers.get('ETag', '')
    if re.fullmatch(r'"[\x21\x23-\x7e]{1,256}"', tag):
        return hashlib.sha256(tag.encode('ascii')).hexdigest()
    return None


def _paths(cache, row):
    directory = artifact_path(cache / 'rf')
    name = row['name']
    if not re.fullmatch(r'stage[12]\.joblib(?:\.part-[0-9]{3,6})?|[A-Za-z_]+\.json', name):
        raise ValueError('Invalid RF asset cache name')
    return directory / name, directory / (name + '.partial'), directory / (name + '.resume.json')


def rf_required_bytes(cache, row):
    complete, pending, _ = _paths(cache, row)
    if _regular(complete) is not None:
        return 0
    info = _regular(pending)
    return row['size_bytes'] - min(info.st_size, row['size_bytes']) if info else row['size_bytes']


def _saved_fingerprint(state, identity):
    if _regular(state) is None:
        return None
    if state.stat().st_size > 4096:
        return None
    try:
        info = read_json(state)
    except (ValueError, UnicodeError):
        return None
    if isinstance(info, dict) and info.get('identity') == identity:
        value = info.get('etag_sha256')
        if isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value):
            return value
    return None


class VerifiedTransfer:
    """Append only a validated byte range and publish only a file with its pinned digest."""

    progress = None

    def _notify(self, name, size, offset, received, reason):
        if self.progress:
            self.progress(name, size, offset, received, reason)

    def _validator(self, headers, identity):
        return _etag_fingerprint(headers)

    def _receive(self, row, pending, state, identity, offset, previous, restart):
        size = row['size_bytes']
        name = row['name']
        try:
            with self._binary(row, offset) as response:
                code = response.status
                tag = self._validator(response.headers, identity)
                if code == 200:
                    start = 0
                    if offset:
                        restart = 'server ignored Range'
                elif (offset and code == 206 and tag is not None and tag == previous and
                      response.headers.get('Content-Range') == f'bytes {offset}-{size - 1}/{size}'):
                    start = offset
                else:
                    return None
                length = response.headers.get('Content-Length')
                if ((length is not None and length != str(size - start)) or
                        response.headers.get('Content-Encoding', 'identity').lower() != 'identity'):
                    return None
                info = _regular(pending)
                if start and (info is None or info.st_size != start):
                    raise ValueError(f'Partial model asset changed before resume: {name}')
                _regular(state)
                with pending.open('ab' if start else 'wb') as output:
                    write_json(state, {'identity': identity, 'etag_sha256': tag})
                    remaining = size - start
                    self._notify(name, size, start, 0, restart)
                    while remaining:
                        block = response.read(min(BUFFER_SIZE, remaining))
                        if not block:
                            raise RuntimeError(f'Model download interrupted: {name}. Retry the install to resume.')
                        remaining -= len(block)
                        output.write(block)
                        self._notify(name, size, start, size - remaining - start, restart)
                    if response.read(1):
                        raise RuntimeError(f'Model download exceeded its declared size: {name}')
                    output.flush()
                    os.fsync(output.fileno())
                return start, restart
        except (URLError, HTTPException, TimeoutError, ConnectionError):
            raise RuntimeError(f'Model download interrupted: {name}. Retry the install to resume.') from None

    def fetch(self, cache, row):
        complete, pending, state = self._cache_paths(cache, row)
        cached = {'name': row['name'], 'bytes': 0, 'sha256': row['sha256'],
                  'source': 'verified_cache', 'action': 'cached', 'size_bytes': row['size_bytes'],
                  'downloaded_bytes': 0, 'resumed_from_bytes': 0}
        if 'asset_id' in row:
            cached['asset_id'] = row['asset_id']
        if _regular(complete) is not None:
            _check(complete, row, row['name'])
            return complete, cached
        pending.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = _regular(pending)
        if info is not None and info.st_size == row['size_bytes']:
            try:
                _check(pending, row, row['name'])
            except ValueError:
                pass  # The completed partial did not verify. Replace it with a fresh transfer.
            else:
                _regular(state)
                _publish(pending, complete)
                state.unlink(missing_ok=True)
                return complete, cached
        row, identity = self._remote_identity(row)
        prior = _saved_fingerprint(state, identity)
        info = _regular(pending)
        offset = info.st_size if info and prior and 0 < info.st_size < row['size_bytes'] else 0
        restart = 'partial file identity or validator changed' if info and info.st_size and not offset else ''
        received = self._receive(row, pending, state, identity, offset, prior, restart)
        if received is None and offset:
            received = self._receive(row, pending, state, identity, 0, None, 'response validator or Content-Range changed')
        if received is None:
            raise ValueError(f'Invalid transfer length or range for model file: {row["name"]}')
        resumed, restart = received
        try:
            _check(pending, row, row['name'])
        except ValueError:
            # Keep an interrupted transfer, but never reuse a complete body
            # that has already failed its published checksum.
            pending.unlink(missing_ok=True)
            state.unlink(missing_ok=True)
            raise
        _publish(pending, complete)
        state.unlink(missing_ok=True)
        downloaded = row['size_bytes'] - resumed
        proof = {'name': row['name'], 'size_bytes': row['size_bytes'], 'bytes': downloaded,
                 'downloaded_bytes': downloaded, 'sha256': row['sha256'], 'source': self.origin,
                 'resumed_from_bytes': resumed,
                 'action': 'resumed' if resumed else ('restarted' if restart else 'downloaded')}
        if restart:
            proof['restart_reason'] = restart
        proof.update(self._receipt_identity(row))
        return complete, proof


class GitHubRF(VerifiedTransfer):
    origin = 'github_release'
    _cache_paths = staticmethod(_paths)

    def _remote_identity(self, row):
        asset_id = self._validate_asset(row)
        row = {**row, 'asset_id': row.get('asset_id', asset_id)}
        return row, {key: row[key] for key in ('asset_id', 'size_bytes', 'sha256')}

    def _receipt_identity(self, row):
        result = {'asset_id': row['asset_id'], 'repository': self.supply['repository'], 'tag': self.supply['tag']}
        if self.release_id is not None:
            result['release_id'] = self.release_id
        return result

    def __init__(self, supply):
        self.supply = supply
        self.opener = build_opener(_NoRedirect())
        self.token = None
        self.assets = None
        self.release_id = None
        self.repo = _API + '/repos/' + supply['repository']

    def _request(self, path, accept, offset=0):
        result = {'Accept': accept,
                  'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'IncFinder-models', 'Accept-Encoding': 'identity'}
        if self.token:
            result['Authorization'] = 'Bearer ' + self.token
        if offset:
            result['Range'] = f'bytes={offset}-'
        return Request(self.repo + path, headers=result)

    def _open_api(self, request, timeout):
        """Retry the same API GET only when GitHub explicitly reports throttling."""
        waited = 0
        for attempt in range(3):
            try:
                return self.opener.open(request, timeout=timeout)
            except HTTPError as exc:
                if exc.code not in (403, 429):
                    raise
                numeric = {}
                for name in ('Retry-After', 'X-RateLimit-Remaining', 'X-RateLimit-Reset'):
                    value = exc.headers.get(name, '')
                    if re.fullmatch(r'[0-9]{1,12}', value):
                        numeric[name] = int(value)
                waits = []
                if 'Retry-After' in numeric:
                    waits.append(numeric['Retry-After'])
                if numeric.get('X-RateLimit-Remaining') == 0 and 'X-RateLimit-Reset' in numeric:
                    waits.append(numeric['X-RateLimit-Reset'] - int(time.time()) + 1)
                if not waits:
                    message = exc.read(4096).lower()
                    if exc.code == 429 or b'secondary rate limit' in message or b'api rate limit exceeded' in message:
                        waits.append(60 * 2**attempt)
                details = ' '.join(f'{key}={value}' for key, value in numeric.items())
                print(f'GitHub API HTTP {exc.code} {details}'.rstrip(), file=sys.stderr, flush=True)
                if not waits:
                    raise
                delay = max(1, max(waits))
                if attempt == 2 or waited + delay > 3605:
                    raise
                exc.close()
                print(f'GitHub API rate limit; retrying the same request in {delay}s', file=sys.stderr, flush=True)
                time.sleep(delay)
                waited += delay

    def _json(self, path):
        try:
            with self._open_api(self._request(path, 'application/vnd.github+json'), timeout=30) as response:
                data = response.read(512 * 1024 + 1)
                if len(data) > 512 * 1024:
                    raise ValueError('GitHub release metadata is too large')
                return json.loads(data)
        except HTTPError as exc:
            code = exc.code
            exc.close()
            raise RuntimeError(f'GitHub RF release authorization or metadata failed (HTTP {code}).') from None
        except (URLError, HTTPException, OSError, ValueError):
            raise RuntimeError('GitHub RF release metadata could not be read.') from None

    def _validate_asset(self, row):
        if self.assets is None:
            if self.supply.get('access') != 'public':
                self.token = _credential()
            release = self._json('/releases/tags/' + quote(self.supply['tag'], safe=''))
            actual_id = release.get('id')
            if (type(actual_id) is not int or actual_id <= 0 or release.get('tag_name') != self.supply['tag']
                    or release.get('draft') is not False or self.supply.get('release_id', actual_id) != actual_id):
                raise ValueError('GitHub RF release identity differs from the pinned release')
            assets = {}
            page = 1
            while True:
                query = f'/releases/{actual_id}/assets?per_page=100'
                if page > 1:
                    query += f'&page={page}'
                entries = self._json(query)
                if not isinstance(entries, list) or len(entries) > 100:
                    raise ValueError('Invalid GitHub release asset listing')
                for asset in entries:
                    ident = asset.get('id')
                    if type(ident) is not int or ident <= 0 or ident in assets:
                        raise ValueError('Invalid or repeated GitHub release asset ID')
                    assets[ident] = asset
                if len(entries) < 100:
                    break
                page += 1
            self.release_id, self.assets = actual_id, assets
        if 'asset_id' in row:
            found = self.assets.get(row['asset_id'])
        else:
            matches = [asset for asset in self.assets.values() if asset.get('name') == row['name']]
            found = matches[0] if len(matches) == 1 else None
        if (found is None or found.get('name') != row['name'] or found.get('size') != row['size_bytes']
                or found.get('digest') != 'sha256:' + row['sha256']):
            raise ValueError(f'GitHub RF asset metadata mismatch: {row["name"]}')
        return found['id']

    def _binary(self, row, offset):
        path = f"/releases/assets/{row['asset_id']}"
        name = row['name']
        try:
            try:
                return self._open_api(self._request(path, 'application/octet-stream', offset), timeout=40)
            except HTTPError as exc:
                code = exc.code
                if offset and code in (412, 416):
                    return exc
                location = exc.headers.get('Location', '')
                exc.close()
                if code not in (301, 302, 303, 307, 308):
                    raise RuntimeError(f'GitHub RF asset request failed for {name} (HTTP {code}).') from None
                headers = {'Accept-Encoding': 'identity'}
                if offset:
                    headers['Range'] = f'bytes={offset}-'
                return self.opener.open(Request(_safe_storage(location), headers=headers), timeout=40)
        except HTTPError as exc:
            code = exc.code
            if offset and code in (412, 416):
                return exc
            exc.close()
            raise RuntimeError(f'GitHub RF asset storage rejected {name} (HTTP {code}).') from None
        except (URLError, HTTPException, OSError, ValueError):
            raise RuntimeError(f'GitHub RF asset transfer could not start: {name}.') from None


class HubFile(VerifiedTransfer):
    origin = 'huggingface_hub'

    def __init__(self, supply):
        self.supply = supply
        self.opener = build_opener(_NoRedirect())

    def _cache_paths(self, cache, row):
        directory = artifact_path(cache / 'ntv3')
        name = row['name']
        if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*', name):
            raise ValueError('Invalid NTv3 download filename')
        return directory / name, directory / (name + '.partial'), directory / (name + '.resume.json')

    def _receipt_identity(self, row):
        return {'repository': self.supply['repository'], 'revision': self.supply['revision']}

    def _remote_identity(self, row):
        from huggingface_hub import get_hf_file_metadata, hf_hub_url
        from huggingface_hub.utils import build_hf_headers

        revision = self.supply['revision']
        self.url = hf_hub_url(self.supply['repository'], row['name'], revision=revision,
                              endpoint='https://huggingface.co')
        try:
            self.auth_headers = build_hf_headers(token=True)
            meta = get_hf_file_metadata(self.url, token=True, timeout=30)
        except Exception:
            raise RuntimeError(f'NTv3 metadata unavailable for {row["name"]}. Check gated access and hf auth login.') from None
        if meta.commit_hash != revision or meta.size != row['size_bytes'] or not meta.etag:
            raise ValueError(f'NTv3 file metadata differs from the frozen revision: {row["name"]}')
        identity = {**self._receipt_identity(row), 'name': row['name'], 'size_bytes': meta.size,
                    'sha256': row['sha256'], 'object_etag': meta.etag}
        return row, identity

    def _validator(self, headers, identity):
        # A pinned Hub revision and its object ETag identify the object even when
        # the CDN omits its own ETag on both responses. A changed CDN ETag restarts.
        body_tag = headers.get('ETag')
        if body_tag is not None and _etag_fingerprint(headers) is None:
            return None
        key = json.dumps([identity['object_etag'], body_tag])
        return hashlib.sha256(key.encode()).hexdigest()

    def _binary(self, row, offset):
        url = self.url
        for _ in range(8):
            target = urlsplit(url)
            host = target.hostname or ''
            if (target.scheme != 'https' or target.username or target.password or target.port not in (None, 443)
                    or not (host == 'huggingface.co' or host.endswith(('.huggingface.co', '.hf.co')))):
                raise ValueError('Invalid Hugging Face storage redirect')
            headers = dict(self.auth_headers) if host == 'huggingface.co' else {}
            headers['Accept-Encoding'] = 'identity'
            if offset:
                headers['Range'] = f'bytes={offset}-'
            try:
                return self.opener.open(Request(url, headers=headers), timeout=60)
            except HTTPError as error:
                code = error.code
                if offset and code in (412, 416):
                    return error
                location = error.headers.get('Location')
                error.close()
                if code in (301, 302, 303, 307, 308) and location:
                    url = urljoin(url, location)
                    continue
                raise RuntimeError(f'NTv3 transfer failed for {row["name"]} (HTTP {code}). Check gated access and hf auth login.') from None
            except (URLError, HTTPException, OSError, ValueError):
                raise RuntimeError(f'NTv3 transfer unavailable for {row["name"]}. Check the network and hf auth login.') from None
        raise RuntimeError('Too many Hugging Face storage redirects')


def download_hub(cache, supply, filename, expected, progress=None):
    transport = HubFile(supply)
    transport.progress = progress
    path, proof = transport.fetch(cache, {'name': filename, 'sha256': expected['sha256'], 'size_bytes': expected['size_bytes']})
    proof.update(transport._receipt_identity({'name': filename}))
    return path, proof
