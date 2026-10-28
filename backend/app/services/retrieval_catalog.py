"""Read the accepted, immutable Stage-2 artifacts as the retrieval authorization.

This is not an importer or another mapping reviewer. Pins identify the already
accepted version; a later owner decision requires an explicit pin update.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from app.core.errors import APIError

ROOT = Path(__file__).resolve().parents[3]
DATASET = 'backend/rag/week3/output/Dataset_MVP_Cleaned.json'
PACKET = 'backend/rag/week5/owner_mapping_review_packet.json'
DECISIONS = 'backend/rag/week5/stage2_mapping_owner_decisions.json'
ACCEPTED_SHA256 = {
    DATASET: '4cb281c200b219defddf6de1b4bb220982aeb85dea45f30862214cfc4f655924',
    PACKET: 'da3c6e8dfaf28bea6f7bf39c21af85a68e5743f9f5bf9668bfa7ed49d39d59e7',
    DECISIONS: 'a61b41e6dfb9ccf56dd2c7da593b6df0ececbbe2a589d92564f54b987217868a',
}


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


class ContextUnavailable(ValueError):
    pass


class ApprovedCorpus:
    def __init__(self, root: Path = ROOT):
        self._root = root.resolve()
        try:
            inputs = {}
            for name, expected in ACCEPTED_SHA256.items():
                blob = (self._root/name).read_bytes()
                if sha(blob) != expected:
                    raise ValueError('accepted input changed')
                inputs[name] = json.loads(blob)
            dataset, packet, decisions = inputs[DATASET], inputs[PACKET], inputs[DECISIONS]
            self._chunks = {c['id']: c for c in dataset['rag_chunks']}
            self._sources = {s['id']: s for s in dataset['source_documents']}
            self._entries = {e['chunk_id']: e for e in packet['entries']}
            self.warning_ids = frozenset(decisions['source_warnings']['chunk_ids'])
            self._roles: dict[str, list[dict]] = {}
            for link in decisions['link_decisions']:
                if link['review_status'] == 'approved':
                    self._roles.setdefault(link['chunk_id'], []).append(
                        {'proposal_key': link['proposal_key'], 'role': link['selected_role']})
            self.approved_ids = frozenset(cid for cid, links in self._roles.items()
                                          if any(link['role'] == 'primary' for link in links))
            if len(self.approved_ids) != 449 or self.approved_ids & self.warning_ids:
                raise ValueError('accepted approval scope differs')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise APIError(503, 'retrieval_catalog_unavailable', 'Hồ sơ kiến thức đã duyệt không khả dụng.') from exc

    def allowed(self, grade: int | None, series: str | None) -> dict[str, str]:
        return {cid: self._chunks[cid]['content_hash'] for cid in sorted(self.approved_ids)
                if (grade is None or self._chunks[cid]['metadata']['grade_level'] == grade)
                and (series is None or self._chunks[cid]['metadata']['series_code'] == series)}

    def matches_candidate(self, row: dict) -> bool:
        cid = str(row.get('chunk_id'))
        if cid not in self.approved_ids:
            return False
        chunk = self._chunks[cid]
        source = self._sources[chunk['source_document_id']]
        return (row.get('content') == chunk['content'] and row.get('content_hash') == chunk['content_hash']
                and sha(chunk['content'].encode('utf-8')) == chunk['content_hash']
                and str(row.get('source_document_id')) == source['id']
                and row.get('source_checksum') == source['file_checksum'])

    def _context_ids(self, cid: str) -> list[str]:
        entry = self._entries[cid]
        return list(dict.fromkeys(entry['context_chunk_ids'] +
                                  ([entry['parent_question_id']] if entry['parent_question_id'] else [])))

    def _view(self, cid: str) -> dict:
        c, entry = self._chunks[cid], self._entries[cid]
        source = deepcopy(self._sources[c['source_document_id']])
        source.update(source_locator=c['source_locator'], page_start=c['page_start'], page_end=c['page_end'])
        return {'chunk_id': cid, 'title': c['title'], 'content': c['content'], 'content_type': c['content_type'],
                'content_sha256': c['content_hash'], 'grade_level': c['metadata']['grade_level'],
                'series_code': c['metadata']['series_code'], 'knowledge_units': deepcopy(self._roles[cid]),
                'source': source, 'metadata': deepcopy(c['metadata']),
                'parent_question_id': entry['parent_question_id'], 'context_chunk_ids': self._context_ids(cid),
                'requires_visual_context': entry['requires_visual_context'],
                'images': [{**deepcopy(image), 'owner_chunk_id': cid} for image in c['metadata']['images']]}

    def bundle(self, cid: str) -> dict:
        """Only approved linked content; never expand the SGK evidence anchors."""
        if cid not in self.approved_ids:
            raise ContextUnavailable('unapproved root')
        seen, visiting, related = set(), set(), []

        def visit(key):
            if key in visiting:
                raise ContextUnavailable('context cycle')
            if key in seen:
                return
            if key not in self.approved_ids or key not in self._entries:
                raise ContextUnavailable('required context is not approved')
            if (self._chunks[key]['metadata']['grade_level'], self._chunks[key]['metadata']['series_code']) != (
                    self._chunks[cid]['metadata']['grade_level'], self._chunks[cid]['metadata']['series_code']):
                raise ContextUnavailable('context crosses grade or series')
            visiting.add(key)
            for linked in self._context_ids(key):
                visit(linked)
            visiting.remove(key)
            seen.add(key)
            if key != cid:
                related.append(key)

        visit(cid)
        views = [self._view(key) for key in [cid, *related]]
        images = {}
        for view in views:
            for image in view['images']:
                path = (self._root/'backend/rag/week3/output'/image['path']).resolve()
                asset_root = (self._root/'backend/rag/week3/output/assets').resolve()
                try:
                    if not path.is_relative_to(asset_root) or sha(path.read_bytes()) != image['sha256']:
                        raise ContextUnavailable('image evidence differs')
                except OSError as exc:
                    raise ContextUnavailable('image evidence missing') from exc
                images.setdefault(image['sha256'], image)
        if set(images) != set(self._entries[cid]['images_sha256']):
            raise ContextUnavailable('required images incomplete')
        root = views[0]
        if root['requires_visual_context'] and not images:
            raise ContextUnavailable('visual context unavailable')
        root['images'] = list(images.values())
        root['context'] = [{**view, 'usage': 'linked_context_only'} for view in views[1:]]
        return root
