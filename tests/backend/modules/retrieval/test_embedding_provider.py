"""Local provider contract tests; ONNX/tokenizer are fakes, never real inference."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'backend'))
os.environ['PYTHON_DOTENV_DISABLED'] = '1'
os.environ['DATABASE_URL'] = ''

import numpy as np
from app.core.config import Settings
from app.core.errors import APIError
from app.services import local_embedding as local
from app.services.query_embedding import EmbeddingProfile, UnavailableQueryEmbedder


def make_bundle(path):
    config = {'hidden_size': 384, 'max_position_embeddings': 512, 'pad_token_id': 0}
    files = {'model.onnx': b'not a model - fake SDK contract fixture', 'tokenizer.json': b'{}',
             'config.json': json.dumps(config).encode()}
    for name, data in files.items(): (path/name).write_bytes(data)
    manifest = {'model_id': local.MODEL_ID, 'dimensions': 384, 'max_tokens': 512,
                'source_revision': '1'*40, 'provenance': 'Synthetic test fixture; not model provenance.',
                'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    (path/'embedding_bundle.json').write_text(json.dumps(manifest), encoding='utf-8')
    return local.inspect_bundle(path)


def make_compact_bundle(path, base):
    path.mkdir()
    files = {'model.onnx': b'compact fixture', 'model.onnx.data': b'weights', 'sentencepiece.bpe.model': b'fixture',
             'config.json': b'{"hidden_size": 384, "max_position_embeddings": 512, "pad_token_id": 1}'}
    for name, data in files.items(): (path/name).write_bytes(data)
    manifest = {'compact_format': local.COMPACT_FORMAT, 'base': base,
                'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    (path/'embedding_bundle.json').write_text(json.dumps(manifest), encoding='utf-8')
    return local.inspect_bundle(path)


class FakeTokenizer:
    def __init__(self): self.calls = []; self.padding = None; self.truncation_disabled = False
    def no_truncation(self): self.truncation_disabled = True
    def id_to_token(self, index): return '<pad>' if index == 0 else None
    def enable_padding(self, **kwargs): self.padding = kwargs
    def encode_batch(self, texts, **kwargs):
        self.calls.extend(texts)
        if any('too long' in t for t in texts):
            return [SimpleNamespace(ids=[1]*513, attention_mask=[1]*513, type_ids=[0]*513) for _ in texts]
        return [SimpleNamespace(ids=[101, 3, 0], attention_mask=[1, 1, 0], type_ids=[0, 0, 0]) for _ in texts]


class FakeSession:
    def __init__(self): self.calls = []; self.bad_output = False
    def get_inputs(self): return [SimpleNamespace(name=n, type='tensor(int64)', shape=['batch', 'sequence']) for n in ('input_ids', 'attention_mask')]
    def get_outputs(self): return [SimpleNamespace(name='last_hidden_state')]
    def run(self, output_names, feed):
        self.calls.append((output_names, feed))
        value = np.zeros((*feed['input_ids'].shape, 384), dtype=np.float32)
        value[:, :2, 0] = 3; value[:, :2, 1] = 4; value[:, 2, :] = 1000
        if self.bad_output: value[:] = np.nan
        return [value]


class LocalProviderTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='provider-test-', dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.bundle = make_bundle(self.path)
        self.tokenizer, self.session = FakeTokenizer(), FakeSession()
        self.constructs = []
        def construct(weights, **kwargs):
            self.constructs.append((weights, kwargs))
            return self.session
        self.ort = SimpleNamespace(SessionOptions=lambda: SimpleNamespace(), InferenceSession=construct)
        self.tokenizers = SimpleNamespace(Tokenizer=SimpleNamespace(from_str=lambda text: self.tokenizer))
        guard = patch('socket.create_connection', side_effect=AssertionError('Network forbidden'))
        guard.start(); self.addCleanup(guard.stop)
        local._configured_local.cache_clear()
        self.addCleanup(local._configured_local.cache_clear)

    def runtime(self):
        return patch.dict(sys.modules, {'onnxruntime': self.ort, 'tokenizers': self.tokenizers})

    def settings(self, **overrides):
        args = dict(embedding_provider='onnx_e5', embedding_local_model_dir=str(self.path),
                    embedding_model=self.bundle.profile.model, embedding_dimensions=384,
                    embedding_version=self.bundle.profile.version)
        args.update(overrides)
        return Settings(**args)

    def test_inspection_is_metadata_only_and_profile_binds_artifacts_and_pipeline(self):
        with patch.object(local.LocalE5Embedder, '_open_runtime', side_effect=AssertionError('No model loading')):
            bundle = local.inspect_bundle(self.path)
            self.assertEqual(bundle.profile, self.bundle.profile)
            self.assertTrue(bundle.profile.version.startswith('e5-local-v1-'))
            self.assertIsInstance(local.get_query_embedder(self.settings()), local.LocalE5Embedder)

    def test_query_document_prefixes_masked_mean_and_l2_normalization(self):
        encoder = local.LocalE5Embedder(self.bundle, self.bundle.profile)
        with self.runtime():
            query = encoder.embed_query('  Chuột\n máy tính ')
            documents = encoder.embed_documents(['Chuột máy tính', ' Bàn phím '])
        self.assertEqual(self.tokenizer.calls, ['query: Chuột máy tính', 'passage: Chuột máy tính', 'passage: Bàn phím'])
        self.assertEqual(len(query), 384)
        self.assertAlmostEqual(query[0], .6); self.assertAlmostEqual(query[1], .8)
        self.assertTrue(all(abs(sum(v*v for v in row)-1) < 1e-6 for row in documents))
        self.assertEqual(len(self.constructs), 1)
        weights, args = self.constructs[0]
        self.assertIsInstance(weights, bytes)
        self.assertEqual(args['providers'], ['CPUExecutionProvider'])
        self.assertEqual(args['sess_options'].intra_op_num_threads, 2)
        self.assertTrue(self.tokenizer.truncation_disabled)
        self.assertEqual(self.tokenizer.padding['direction'], 'right')

    def test_document_batches_are_bounded_and_empty_input_does_not_load_model(self):
        encoder = local.LocalE5Embedder(self.bundle, self.bundle.profile)
        self.assertEqual(encoder.embed_documents([]), [])
        self.assertEqual(self.constructs, [])
        with self.runtime(): self.assertEqual(len(encoder.embed_documents(['x']*17)), 17)
        self.assertEqual([feed['input_ids'].shape[0] for _, feed in self.session.calls], [8, 8, 1])

    def test_overlength_is_rejected_before_inference_without_truncation(self):
        with self.runtime(), self.assertRaises(APIError) as error:
            local.LocalE5Embedder(self.bundle, self.bundle.profile).embed_query('too long')
        self.assertEqual(error.exception.code, 'embedding_input_too_long')
        self.assertEqual(self.session.calls, [])

    def test_invalid_or_empty_text_never_loads_runtime(self):
        encoder = local.LocalE5Embedder(self.bundle, self.bundle.profile)
        for text in ['', ' \n ', '\ud800', 'a\x00b']:
            with self.subTest(text=repr(text)), self.assertRaises(APIError): encoder.embed_query(text)
        self.assertEqual(self.constructs, [])

    def test_wrong_dimension_model_or_version_is_rejected(self):
        for profile in [EmbeddingProfile(local.MODEL_ID, 768, self.bundle.profile.version),
                        EmbeddingProfile('other', 384, self.bundle.profile.version),
                        EmbeddingProfile(local.MODEL_ID, 384, 'unmatched-version')]:
            with self.subTest(profile=profile), self.assertRaises(APIError) as error:
                local.LocalE5Embedder(self.bundle, profile)
            self.assertEqual(error.exception.code, 'embedding_profile_mismatch')

    def test_modified_artifact_is_rejected_before_runtime_open(self):
        encoder = local.LocalE5Embedder(self.bundle, self.bundle.profile)
        (self.path/'model.onnx').write_bytes(b'changed')
        with self.runtime(), self.assertRaises(APIError): encoder.embed_query('x')
        self.assertEqual(self.constructs, [])

    def test_compact_bundle_keeps_stored_vector_version_and_loads_with_low_memory(self):
        compact = make_compact_bundle(self.path/'compact', self.bundle.manifest)
        self.assertTrue(compact.compact)
        self.assertEqual(compact.profile, self.bundle.profile)
        entries, processor_files = [], []
        self.ort.SessionOptions = lambda: SimpleNamespace(add_session_config_entry=lambda *pair: entries.append(pair))
        def processor(model_file):
            processor_files.append(Path(model_file).name)
            # Mã 0 của sentencepiece là "không biết"; câu dài/ngắn để kiểm phần đệm.
            return SimpleNamespace(encode=lambda text: [5, 0, 7] if 'dài' in text else [5])
        with patch.dict(sys.modules, {'onnxruntime': self.ort, 'tokenizers': None,
                                      'sentencepiece': SimpleNamespace(SentencePieceProcessor=processor)}):
            local.LocalE5Embedder(compact, compact.profile, 1).embed_documents(['câu dài', 'ngắn'])
        feed = self.session.calls[0][1]
        self.assertEqual(feed['input_ids'].tolist(), [[0, 6, 3, 8, 2], [0, 6, 2, 1, 1]])
        self.assertEqual(feed['attention_mask'].tolist(), [[1]*5, [1, 1, 1, 0, 0]])
        weights, args = self.constructs[0]
        self.assertEqual(Path(weights), (self.path/'compact'/'model.onnx').resolve())
        self.assertFalse(args['sess_options'].enable_cpu_mem_arena)
        self.assertIn(('session.disable_prepacking', '1'), entries)
        self.assertEqual(processor_files, ['sentencepiece.bpe.model'])

    def test_compact_bundle_rejects_changed_files_and_unknown_format(self):
        compact = make_compact_bundle(self.path/'compact', self.bundle.manifest)
        manifest = compact.directory/'embedding_bundle.json'
        original = manifest.read_text(encoding='utf-8')
        manifest.write_text(original.replace(local.COMPACT_FORMAT, 'khac'), encoding='utf-8')
        with self.assertRaises(APIError): local.inspect_bundle(compact.directory)
        manifest.write_text(original, encoding='utf-8')
        for name in ('model.onnx.data', 'sentencepiece.bpe.model'):
            content = (compact.directory/name).read_bytes()
            (compact.directory/name).write_bytes(b'changed')
            with self.subTest(name=name), self.assertRaises(APIError): local.inspect_bundle(compact.directory)
            (compact.directory/name).write_bytes(content)

    def test_docker_image_declares_the_version_of_the_pinned_model(self):
        base = json.loads((ROOT/'backend/scripts/e5_base_bundle.json').read_bytes())
        compact = make_compact_bundle(self.path/'compact', base)
        self.assertIn('EMBEDDING_VERSION='+compact.profile.version, (ROOT/'backend/Dockerfile').read_text(encoding='utf-8'))

    def test_revision_and_tokenizer_changes_invalidate_profile_identity(self):
        manifest = deepcopy(self.bundle.manifest)
        manifest['source_revision'] = '2'*40
        (self.path/'embedding_bundle.json').write_text(json.dumps(manifest), encoding='utf-8')
        self.assertNotEqual(local.inspect_bundle(self.path).profile.version, self.bundle.profile.version)

    def test_missing_package_or_manifest_never_downloads(self):
        with self.assertRaises(APIError): local.inspect_bundle(self.path/'absent')
        encoder = local.LocalE5Embedder(self.bundle, self.bundle.profile)
        with patch.dict(sys.modules, {'onnxruntime': None}), self.assertRaises(APIError) as error:
            encoder.embed_query('x')
        self.assertEqual(error.exception.code, 'embedding_dependency_unavailable')

    def test_invalid_session_output_fails_without_fake_fallback(self):
        self.session.bad_output = True
        with self.runtime(), self.assertRaises(APIError):
            local.LocalE5Embedder(self.bundle, self.bundle.profile).embed_query('x')

    def test_disabled_provider_and_lazy_cached_configured_provider(self):
        self.assertIsInstance(local.get_query_embedder(self.settings(embedding_provider='none')), UnavailableQueryEmbedder)
        first = local.get_query_embedder(self.settings())
        self.assertIs(first, local.get_query_embedder(self.settings()))
        self.assertEqual(self.constructs, [])
        with self.assertRaises(APIError): local.get_query_embedder(self.settings(embedding_local_model_dir=''))
        with self.assertRaises(ValueError): self.settings(embedding_provider='remote')

    def test_factory_is_wired_into_existing_retrieval_dependency(self):
        from app.api.routes import retrieval
        provider = local.get_query_embedder(self.settings())
        with patch.object(retrieval, 'get_settings', return_value=self.settings()), \
             patch.object(retrieval, 'get_query_embedder', return_value=provider) as factory:
            service = retrieval.get_retrieval_service()
        self.assertIs(service.embedder, provider)
        factory.assert_called_once()
        self.assertEqual(self.constructs, [])

    def test_document_input_hash_uses_passage_preprocessing(self):
        expected = hashlib.sha256('passage: Các bước'.encode()).hexdigest()
        self.assertEqual(local.document_input_sha(' Ca\u0301c\n bước '), expected)
        self.assertNotEqual(local.document_input_sha('Các bước'), hashlib.sha256('query: Các bước'.encode()).hexdigest())


if __name__ == '__main__': unittest.main()
