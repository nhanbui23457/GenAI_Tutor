"""Owner approval is exact per chunk/KU; proposal and import state stay separate."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'backend/scripts'))
import review_owner_mapping_approval as approval

HOLD_IDS = {
    '3da838d0-8dd8-571a-8095-4c01cc75c767', '75c8e39b-8e49-587a-9ef0-34f53179762a',
    '03104267-0fe9-5163-8687-54e1b571cef4', '118067e8-dd3d-585a-831a-a1b18be160a1',
    '4fe4273e-7763-5ef5-aa84-3a8ed81c595e', '5298a7cb-0007-5210-80bc-594e838a7c24',
    '5d717333-e97a-57a6-b48f-3472a21e6693', 'a6cb5eef-f4f2-5b4b-9b5f-92dd9fa50e03',
    'f57203b4-ffac-5f88-8352-919fd5450a7c'}


class OwnerMappingApprovalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.loaded = approval.load(ROOT)
        cls.result = approval.build(cls.loaded)

    def setUp(self):
        self.data = deepcopy(self.loaded)
        self.record = self.data['record']
        self.links = self.record['link_decisions']
        self.packet = self.data['baseline']['packet']

    def invalid(self, message):
        with self.assertRaisesRegex(approval.scope.proposal.legacy.stage1.AuditError, message):
            approval.build(self.data)

    def test_exact_449_primary_and_11_supporting_without_mutating_inputs(self):
        original = deepcopy(self.data)
        result = approval.build(self.data)
        self.assertEqual(self.data, original)
        primaries = {(d['chunk_id'], d['proposal_key']) for d in self.links if d['selected_role'] == 'primary'}
        supporting = {(d['chunk_id'], d['proposal_key']) for d in self.links if d['selected_role'] == 'supporting'}
        self.assertEqual(primaries, {(e['chunk_id'], e['primary_proposal']) for e in self.packet['entries'] if e['chunk_id'] not in HOLD_IDS})
        self.assertEqual(supporting, {(e['chunk_id'], k) for e in self.packet['entries'] if e['owner_review_bucket'] == 'D_MULTI' for k in e['supporting_proposals']})
        self.assertEqual((len(primaries), len(supporting)), (449, 11))
        self.assertEqual(result['summary']['approved_links_total'], 460)
        self.assertEqual(result['summary']['pending_primary_chunks'], 204)

    def test_all_204_pending_chunks_and_78_warning_ids_stay_outside_approval(self):
        expected = HOLD_IDS | {cid for ids in self.packet['exclusions'].values() for cid in ids}
        actual = {cid for group in self.record['pending_groups'].values() for cid in group['chunk_ids']}
        approved = {d['chunk_id'] for d in self.links if d['review_status'] == 'approved'}
        self.assertEqual(actual, expected)
        self.assertEqual(len(actual), 204)
        self.assertFalse(actual & approved)
        self.assertEqual(len(actual | approved), 653)
        self.assertFalse(set(self.record['source_warnings']['chunk_ids']) & approved)
        self.assertEqual(len(self.record['source_warnings']['chunk_ids']), 78)
        for group in self.record['pending_groups'].values():
            self.assertEqual(group['review_status'], 'needs_review')
            self.assertIsNone(group['selected_role'])

    def test_approved_primary_does_not_approve_its_null_g3_types_link(self):
        links = [d for d in self.links if d['chunk_id'] == 'e2ab7527-d94e-58cd-8dbb-3920742c9bf9']
        primary = [d for d in links if d['selected_role'] == 'primary']
        null = next(d for d in links if d['proposal_key'] == 'g3-types')
        self.assertEqual(len(primary), 1)
        self.assertIsNone(null['selected_role'])
        self.assertEqual(null['review_status'], 'needs_review')
        self.assertEqual(self.result['summary']['fully_approved_packet_chunks'], 448)
        null.update(selected_role='supporting', review_status='approved')
        self.invalid('Unauthorized role or decision')

    def test_every_held_id_rejects_accidental_primary_approval(self):
        for cid in HOLD_IDS:
            with self.subTest(chunk_id=cid):
                d = next(d for d in self.links if d['chunk_id'] == cid)
                original = deepcopy(d)
                d.update(selected_role='primary', review_status='approved', decision_basis='owner_primary_449')
                self.invalid('Unauthorized role or decision')
                d.clear(); d.update(original)

    def test_same_approval_count_cannot_swap_in_a_held_id(self):
        approved = next(d for d in self.links if d['selected_role'] == 'primary')
        held = next(d for d in self.links if d['chunk_id'] in HOLD_IDS)
        for key in ('selected_role', 'review_status', 'decision_basis'):
            approved[key], held[key] = held[key], approved[key]
        self.invalid('Unauthorized role or decision')

    def test_each_excluded_group_cannot_supply_a_replacement_link(self):
        original = deepcopy(self.links[0])
        for group, ids in self.packet['exclusions'].items():
            with self.subTest(group=group):
                self.links[0]['chunk_id'] = ids[0]
                self.invalid('470 packet links')
                self.links[0].clear(); self.links[0].update(original)

    def test_supporting_never_copies_primary_role(self):
        d = next(d for d in self.links if d['selected_role'] == 'supporting')
        d['selected_role'] = 'primary'
        self.invalid('Unauthorized role or decision')

    def test_supporting_cannot_move_to_the_primary_ku(self):
        d = next(d for d in self.links if d['selected_role'] == 'supporting')
        d['proposal_key'] = next(e for e in self.packet['entries'] if e['chunk_id'] == d['chunk_id'])['primary_proposal']
        self.invalid('470 packet links')

    def test_missing_supporting_is_not_reconstructed(self):
        self.links.remove(next(d for d in self.links if d['selected_role'] == 'supporting'))
        self.invalid('470 packet links')

    def test_duplicate_unknown_and_extra_links_are_rejected(self):
        original = deepcopy(self.links)
        for mode in ('duplicate', 'unknown', 'extra'):
            with self.subTest(mode=mode):
                self.links[:] = deepcopy(original)
                if mode == 'duplicate': self.links[-1] = deepcopy(self.links[0])
                elif mode == 'unknown': self.links[0]['proposal_key'] = 'unapproved-new-ku'
                else: self.links.append(deepcopy(self.links[0]))
                self.invalid('470 packet links')

    def test_last_confirmed_hold_cannot_be_omitted(self):
        self.record['scope']['held_organize_ids'].pop()
        self.invalid('Exact nine held IDs')

    def test_pending_group_members_and_states_cannot_change(self):
        group = self.record['pending_groups']['58_source_primary_ids']
        original = deepcopy(group)
        for field, value in [('review_status', 'approved'), ('selected_role', 'primary'), ('ready_for_import', True), ('chunk_ids', group['chunk_ids'][1:])]:
            with self.subTest(field=field):
                group.clear(); group.update(deepcopy(original)); group[field] = value
                self.invalid('Pending group must remain unapproved')

    def test_warning_removal_and_reinterpretation_are_rejected(self):
        warnings = self.record['source_warnings']
        original = deepcopy(warnings)
        for field, value in [('count', 77), ('chunk_ids', warnings['chunk_ids'][1:]), ('assessments_sha256', '0'*64), ('policy_sha256', '0'*64), ('removal_authorized', True)]:
            with self.subTest(field=field):
                warnings.clear(); warnings.update(deepcopy(original)); warnings[field] = value
                self.invalid('78 source warnings')

    def test_snapshot_role_content_and_evidence_hash_cannot_drift(self):
        d = self.links[0]
        original = deepcopy(d)
        for field, value in [('content_sha256', '0'*64), ('packet_link_sha256', '0'*64), ('role_proposal', 'supporting')]:
            with self.subTest(field=field):
                d.clear(); d.update(original); d[field] = value
                self.invalid('Link snapshot differs')

    def test_input_pin_change_is_rejected(self):
        self.record['input_sha256'][approval.scope.PACKET] = '0'*64
        self.invalid('Decision input checksum mismatch')

    def test_import_db_stage3_or_edit_controls_cannot_be_enabled(self):
        for key in self.record['controls']:
            with self.subTest(control=key):
                self.record['controls'][key] = True
                self.invalid('Forbidden execution or edit authorization')
                self.record['controls'][key] = False
        self.links[0]['ready_for_import'] = True
        self.invalid('Link cannot authorize import')

    def test_extra_approval_container_is_not_silently_ignored(self):
        self.record['extra_approvals'] = [{'chunk_id': next(iter(HOLD_IDS)), 'selected_role': 'primary'}]
        self.invalid('additional approval containers')

    def test_default_is_read_only_offline_and_does_not_generate_decisions(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('Network forbidden')), \
             patch.object(approval, 'write_reports', side_effect=AssertionError('Default must not write')), \
             redirect_stdout(io.StringIO()) as output:
            code = approval.main([])
        self.assertEqual(code, 0, output.getvalue())

    def test_stored_reports_reproduce_and_all_48_manifest_hashes_match(self):
        self.assertEqual(approval.scope.read(ROOT, approval.JSON_REPORT), self.result)
        self.assertEqual((ROOT/approval.MD_REPORT).read_bytes(), approval.markdown(self.result).encode('utf-8'))
        manifest = approval.scope.read(ROOT, approval.MANIFEST)
        self.assertEqual(len(manifest['files']), 48)
        for path, meta in manifest['files'].items():
            blob = (ROOT/path).read_bytes()
            self.assertEqual((approval.sha(blob), len(blob)), (meta['sha256'], meta['bytes']), path)

    def test_reports_reproducible_and_missing_record_invalidates_only_new_reports(self):
        manifest = approval.scope.read(ROOT, approval.scope.MANIFEST)
        paths = set(manifest['files']) | {approval.scope.MANIFEST, approval.DECISIONS, approval.SCRIPT, approval.TEST}
        with tempfile.TemporaryDirectory(prefix='.owner-approval-test-', dir=ROOT/'backend/tests/retrieval') as temp:
            root = Path(temp)
            for path in paths:
                target = root/path
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/path, target)
            before = {p: (root/p).read_bytes() for p in paths}
            approval.write_reports(root, self.result)
            outputs = {p: (root/p).read_bytes() for p in (approval.JSON_REPORT, approval.MD_REPORT, approval.MANIFEST)}
            approval.write_reports(root, self.result)
            self.assertTrue(all((root/p).read_bytes() == b for p, b in outputs.items()))
            self.assertTrue(all((root/p).read_bytes() == b for p, b in before.items()))
            (root/approval.DECISIONS).unlink()
            with redirect_stdout(io.StringIO()):
                code = approval.main(['--root', str(root), '--write-reports'])
            self.assertEqual(code, 2)
            failed = approval.scope.read(root, approval.JSON_REPORT)
            self.assertEqual(failed['integrity_status'], 'incomplete')
            self.assertNotIn('approved_primary_chunk_ids', failed)
            self.assertEqual(approval.scope.read(root, approval.MANIFEST)['integrity_status'], 'incomplete')
            self.assertFalse(approval.scope.read(root, approval.MANIFEST)['ready_for_import'])
            self.assertTrue(all((root/p).read_bytes() == b for p, b in before.items() if p != approval.DECISIONS))
            self.assertFalse(list((root/approval.FOLDER).glob('.owner-approval-*.tmp')))


if __name__ == '__main__':
    unittest.main()
