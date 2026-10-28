"""Owner-authorized download of exactly three files from the official E5 repo.

Uses public HTTPS without Hub credentials. Pin a full revision; never called by
the runtime adapter. No dependency installer, alternate model, DB or inference.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import build_opener, HTTPRedirectHandler, Request

ROOT = Path(__file__).resolve().parents[2]
REPO = 'intfloat/multilingual-e5-small'
FILES = ('onnx/model.onnx', 'onnx/tokenizer.json', 'onnx/config.json')


class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlparse(newurl)
        host = target.hostname or ''
        if target.scheme != 'https' or not any(host == domain or host.endswith('.'+domain)
                for domain in ('huggingface.co', 'hf.co', 'xethub.hf.co')):
            raise ValueError('Unexpected artifact redirect host')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify_file(path, entry):
    digest, blob = hashlib.sha256(), hashlib.sha1()
    size = path.stat().st_size
    if size != entry['size']: raise ValueError('Artifact size mismatch')
    blob.update(('blob '+str(size)+'\0').encode())
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024*1024), b''):
            digest.update(block); blob.update(block)
    expected = entry.get('lfs', {}).get('sha256')
    if expected:
        if digest.hexdigest() != expected: raise ValueError('Upstream LFS SHA-256 mismatch')
    elif blob.hexdigest() != entry['blobId']:
        raise ValueError('Upstream Git blob SHA-1 mismatch')
    return digest.hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--revision', required=True)
    args = parser.parse_args(argv)
    if not re.fullmatch('[0-9a-f]{40}', args.revision): raise ValueError('Full commit SHA required')
    directory = ROOT/'backend/models/multilingual-e5-small'/args.revision
    directory.mkdir(parents=True, exist_ok=True)
    for filename in ('model.onnx','tokenizer.json','config.json','embedding_bundle.json'):
        check = subprocess.run(['git','check-ignore','-q',str(directory/filename)], cwd=ROOT)
        if check.returncode != 0: raise ValueError('Model directory must be Git-ignored')
    opener = build_opener(SafeRedirect())
    def open_public(url):
        return opener.open(Request(url, headers={'User-Agent':'GenAI-Tutor-authorized-local-model-check'}), timeout=60)
    metadata_url = f'https://huggingface.co/api/models/{REPO}/revision/{args.revision}?blobs=true'
    with open_public(metadata_url) as response: metadata = json.load(response)
    if metadata['id'] != REPO or metadata.get('author') != 'intfloat' or metadata['sha'] != args.revision:
        raise ValueError('Official repository/revision mismatch')
    if metadata.get('cardData', {}).get('license') != 'mit': raise ValueError('License differs; review required')
    entries = {f['rfilename']:f for f in metadata['siblings'] if f['rfilename'] in FILES}
    if set(entries) != set(FILES): raise ValueError('Required official ONNX files missing')
    if shutil.disk_usage(directory).free < sum(f['size'] for f in entries.values())+512*1024**2:
        raise ValueError('Insufficient disk space')
    hashes, upstream = {}, {}
    for remote_name in FILES:
        entry = entries[remote_name]
        destination = directory/Path(remote_name).name
        url = f'https://huggingface.co/{REPO}/resolve/{args.revision}/{remote_name}'
        if not destination.exists():
            partial = destination.with_suffix(destination.suffix+'.part')
            if partial.exists(): raise ValueError('Partial artifact exists; inspect before resuming')
            print(json.dumps({'downloading':remote_name,'expected_bytes':entry['size']}),flush=True)
            with open_public(url) as response, partial.open('xb') as handle:
                count, next_report = 0, 64*1024**2
                for block in iter(lambda: response.read(1024*1024), b''):
                    handle.write(block); count += len(block)
                    if count > entry['size']: raise ValueError('Artifact larger than upstream metadata')
                    if count >= next_report:
                        print(json.dumps({'file':remote_name,'downloaded_bytes':count}),flush=True)
                        next_report += 64*1024**2
            verify_file(partial, entry)
            partial.replace(destination)
        hashes[destination.name] = verify_file(destination, entry)
        upstream[destination.name] = {'repository_path':remote_name,'resolve_url':url,'bytes':entry['size'],
            'git_blob_id':entry['blobId'],'upstream_lfs_sha256':entry.get('lfs',{}).get('sha256'),
            'verified_by':'upstream_lfs_sha256' if entry.get('lfs') else 'upstream_git_blob_sha1'}
        print(json.dumps({'verified':remote_name,'sha256':hashes[destination.name]}),flush=True)
    config = json.loads((directory/'config.json').read_bytes())
    if config['hidden_size'] != 384 or config['max_position_embeddings'] < 512:
        raise ValueError('Official config incompatible with adapter')
    manifest = {'model_id':REPO,'dimensions':384,'max_tokens':512,'source_revision':args.revision,
        'provenance':f'Public HTTPS from https://huggingface.co/{REPO} at pinned commit {args.revision}; file bytes verified against the repository revision API LFS SHA-256 or Git blob ID.',
        'license':'mit','license_evidence_url':metadata_url,'files':hashes,'upstream_files':upstream}
    manifest_path = directory/'embedding_bundle.json'
    serialized = json.dumps(manifest,ensure_ascii=False,indent=2)+'\n'
    if manifest_path.exists() and manifest_path.read_text(encoding='utf-8') != serialized:
        raise ValueError('Existing bundle manifest differs; not overwritten')
    manifest_path.write_text(serialized,encoding='utf-8')
    print(json.dumps({'status':'verified_bundle','directory':directory.relative_to(ROOT).as_posix(),
                      'revision':args.revision,'license':'mit','downloaded_artifact_count':3}),flush=True)
    return 0


if __name__ == '__main__':
    try: sys.exit(main())
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
        # Signed CDN redirects/credentials must not appear in an exception dump.
        print(json.dumps({'status':'blocked','error_type':type(exc).__name__,
                          'http_status':getattr(exc,'code',None)}),file=sys.stderr)
        sys.exit(2)
