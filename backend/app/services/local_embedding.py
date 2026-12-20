"""Local E5 ONNX inference. No Hub client, download path, or fake fallback."""
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import threading
from types import SimpleNamespace
import unicodedata

from app.core.errors import APIError
from app.services.query_embedding import EmbeddingProfile, UnavailableQueryEmbedder, checked_vector

MODEL_ID = 'intfloat/multilingual-e5-small'
DIMENSIONS = 384
MAX_TOKENS = 512
PIPELINE = 'e5-query-passage-mean-l2-nfc-whitespace-reject-overlength-v1'
FILES = ('model.onnx', 'tokenizer.json', 'config.json')
# Bản nén cho máy ít RAM (scripts/build_compact_e5.py): cùng model, chỉ bảng từ vựng
# lưu dạng int8, trọng số nằm ở tệp .data riêng và tách từ bằng sentencepiece.
COMPACT_FORMAT = 'e5-compact-int8-vocab-v1'
COMPACT_FILES = ('model.onnx', 'model.onnx.data', 'sentencepiece.bpe.model', 'config.json')


def file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def prepare_text(text: str, kind: str) -> str:
    if kind not in ('query', 'passage') or not isinstance(text, str) or '\x00' in text:
        raise APIError(422, 'embedding_input_invalid', 'Văn bản embedding không hợp lệ.')
    try:
        text.encode('utf-8')
    except UnicodeEncodeError as exc:
        raise APIError(422, 'embedding_input_invalid', 'Văn bản embedding không hợp lệ.') from exc
    text = ' '.join(unicodedata.normalize('NFC', text).split())
    if not text:
        raise APIError(422, 'embedding_input_invalid', 'Văn bản embedding không được rỗng.')
    return kind + ': ' + text


def document_input_sha(text: str) -> str:
    return hashlib.sha256(prepare_text(text, 'passage').encode('utf-8')).hexdigest()


@dataclass(frozen=True)
class ModelBundle:
    directory: Path
    profile: EmbeddingProfile
    manifest: dict
    pad_token_id: int
    compact: bool = False


def inspect_bundle(directory: Path) -> ModelBundle:
    """Hash local files and derive the profile; never load an inference session."""
    directory = directory.resolve()
    try:
        document = json.loads((directory/'embedding_bundle.json').read_bytes())
        compact = 'compact_format' in document
        if compact and document['compact_format'] != COMPACT_FORMAT:
            raise ValueError('unsupported compact bundle')
        # Bản nén cho ra cùng vector với gói gốc (script tạo gói đã đối chiếu), nên mang
        # phiên bản của gói gốc: vector đã lưu trong database dùng tiếp được.
        manifest = document['base'] if compact else document
        names, hashes = (COMPACT_FILES, document['files']) if compact else (FILES, manifest['files'])
        if (manifest['model_id'] != MODEL_ID or manifest['dimensions'] != DIMENSIONS
                or manifest['max_tokens'] != MAX_TOKENS or not re.fullmatch(r'[0-9a-f]{40}', manifest['source_revision'])
                or not isinstance(manifest['provenance'], str) or not manifest['provenance'].strip()
                or set(manifest['files']) != set(FILES) or set(hashes) != set(names)):
            raise ValueError('unsupported model bundle identity')
        for name in names:
            path = (directory/name).resolve()
            expected = hashes[name]
            if not path.is_relative_to(directory) or not re.fullmatch(r'[0-9a-f]{64}', expected) or file_sha(path) != expected:
                raise ValueError('model artifact checksum mismatch')
        config = json.loads((directory/'config.json').read_bytes())
        if config['hidden_size'] != DIMENSIONS or config['max_position_embeddings'] < MAX_TOKENS:
            raise ValueError('model configuration differs')
        pad = config['pad_token_id']
        if isinstance(pad, bool) or not isinstance(pad, int) or pad < 0:
            raise ValueError('invalid pad token')
        identity = json.dumps({'manifest': manifest, 'pipeline': PIPELINE}, sort_keys=True, separators=(',', ':')).encode()
        version = 'e5-local-v1-' + hashlib.sha256(identity).hexdigest()
        return ModelBundle(directory, EmbeddingProfile(MODEL_ID, DIMENSIONS, version), manifest, pad, compact)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise APIError(503, 'embedding_bundle_invalid', 'Gói model local chưa có hoặc không khớp checksum/profile.') from exc


class SentencePieceTokenizer:
    """Mã từ giống hệt tokenizer.json của model (bộ từ vựng XLM-R), tốn ít RAM hơn nhiều."""
    BOS, EOS, UNKNOWN = 0, 2, 3

    def __init__(self, processor, pad_token_id: int):
        self.processor, self.pad = processor, pad_token_id

    def encode_batch(self, texts, add_special_tokens=True):
        # XLM-R chèn thêm một mã đặc biệt ở đầu bảng nên mọi mã sentencepiece lệch 1.
        rows = [[i + 1 if i else self.UNKNOWN for i in self.processor.encode(text)] for text in texts]
        if add_special_tokens:
            rows = [[self.BOS, *row, self.EOS] for row in rows]
        width = max(map(len, rows))
        return [SimpleNamespace(ids=row + [self.pad]*(width-len(row)),
                                attention_mask=[1]*len(row) + [0]*(width-len(row)),
                                type_ids=[0]*width) for row in rows]


class LocalE5Embedder:
    def __init__(self, bundle: ModelBundle, profile: EmbeddingProfile, cpu_threads: int = 2):
        if profile != bundle.profile:
            raise APIError(503, 'embedding_profile_mismatch', 'Profile cấu hình không khớp gói model local.')
        if not 1 <= cpu_threads <= 16:
            raise ValueError('cpu_threads must be between 1 and 16')
        self.bundle, self.profile, self.cpu_threads = bundle, profile, cpu_threads
        self._runtime = None
        self._lock = threading.Lock()

    def _open_runtime(self):
        # All imports are optional and lazy. Neither tokenizer nor ORT uses a
        # model name/URL.
        import numpy as np
        import onnxruntime as ort

        current = inspect_bundle(self.bundle.directory)
        if current.profile != self.profile:
            raise ValueError('model changed before loading')
        options = ort.SessionOptions()
        options.intra_op_num_threads = self.cpu_threads
        options.inter_op_num_threads = 1
        load = self._load_compact if current.compact else self._load_full
        tokenizer, weights = load(current, options)
        session = ort.InferenceSession(weights, sess_options=options, providers=['CPUExecutionProvider'])
        inputs = {item.name: item for item in session.get_inputs()}
        if (set(inputs) not in ({'input_ids', 'attention_mask'}, {'input_ids', 'attention_mask', 'token_type_ids'})
                or any(v.type != 'tensor(int64)' or len(v.shape) != 2 or isinstance(v.shape[1], int) for v in inputs.values())):
            raise ValueError('expected dynamic int64 token inputs')
        if 'last_hidden_state' not in {item.name for item in session.get_outputs()}:
            raise ValueError('expected last_hidden_state output')
        return tokenizer, session, np, set(inputs)

    @staticmethod
    def _load_compact(current: ModelBundle, options):
        """Đổi một chút tốc độ lấy RAM: gói Free của Render chỉ có 512 MB."""
        from sentencepiece import SentencePieceProcessor

        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        options.add_session_config_entry('session.disable_prepacking', '1')
        processor = SentencePieceProcessor(model_file=str(current.directory/'sentencepiece.bpe.model'))
        # Đưa đường dẫn để ONNX Runtime ánh xạ thẳng tệp .data từ đĩa, không chép vào RAM.
        return SentencePieceTokenizer(processor, current.pad_token_id), str(current.directory/'model.onnx')

    @staticmethod
    def _load_full(current: ModelBundle, options):
        from tokenizers import Tokenizer

        # Passing model bytes also avoids loading unpinned shards.
        weights = (current.directory/'model.onnx').read_bytes()
        tokenizer_bytes = (current.directory/'tokenizer.json').read_bytes()
        if (hashlib.sha256(weights).hexdigest() != current.manifest['files']['model.onnx']
                or hashlib.sha256(tokenizer_bytes).hexdigest() != current.manifest['files']['tokenizer.json']):
            raise ValueError('model changed while loading')
        tokenizer = Tokenizer.from_str(tokenizer_bytes.decode('utf-8'))
        tokenizer.no_truncation()
        pad_token = tokenizer.id_to_token(current.pad_token_id)
        if pad_token is None:
            raise ValueError('pad token absent from tokenizer')
        tokenizer.enable_padding(direction='right', pad_id=current.pad_token_id, pad_token=pad_token)
        return tokenizer, weights

    def _encode(self, texts: list[str], kind: str) -> list[tuple[float, ...]]:
        prepared = [prepare_text(text, kind) for text in texts]
        if not prepared:
            return []
        try:
            with self._lock:
                if self._runtime is None:
                    self._runtime = self._open_runtime()
                tokenizer, session, np, inputs = self._runtime
                result = []
                # Small CPU batches; reject overlength rather than silently
                # truncating the approved document or re-chunking Week 3.
                for start in range(0, len(prepared), 8):
                    encoded = tokenizer.encode_batch(prepared[start:start+8], add_special_tokens=True)
                    if any(len(e.ids) > MAX_TOKENS for e in encoded):
                        raise APIError(422, 'embedding_input_too_long', 'Văn bản vượt giới hạn 512 token; chưa tạo vector cho lô này.')
                    feed = {'input_ids': np.asarray([e.ids for e in encoded], dtype=np.int64),
                            'attention_mask': np.asarray([e.attention_mask for e in encoded], dtype=np.int64)}
                    if 'token_type_ids' in inputs:
                        feed['token_type_ids'] = np.asarray([e.type_ids for e in encoded], dtype=np.int64)
                    hidden = np.asarray(session.run(['last_hidden_state'], feed)[0], dtype=np.float32)
                    if hidden.shape != (*feed['input_ids'].shape, DIMENSIONS) or not np.isfinite(hidden).all():
                        raise ValueError('invalid model output')
                    mask = feed['attention_mask'][..., None]
                    counts = mask.sum(axis=1)
                    if (counts == 0).any():
                        raise ValueError('empty attention mask')
                    pooled = (hidden * mask).sum(axis=1) / counts
                    norms = np.linalg.norm(pooled, axis=1, keepdims=True)
                    if (norms == 0).any() or not np.isfinite(norms).all():
                        raise ValueError('invalid embedding norm')
                    result.extend(checked_vector(v.tolist(), self.profile) for v in pooled / norms)
                return result
        except APIError:
            raise
        except ImportError as exc:
            raise APIError(503, 'embedding_dependency_unavailable', 'Thiếu thư viện chạy model local (requirements-embedding.txt).') from exc
        except Exception as exc:
            raise APIError(503, 'embedding_unavailable', 'Model embedding local chưa sẵn sàng hoặc chạy không thành công.') from exc

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._encode([text], 'query')[0]

    def embed_documents(self, texts: list[str]) -> list[tuple[float, ...]]:
        return self._encode(texts, 'passage')


@lru_cache(maxsize=2)
def _configured_local(directory: str, model: str, dimensions: int, version: str, threads: int):
    return LocalE5Embedder(inspect_bundle(Path(directory)), EmbeddingProfile(model, dimensions, version), threads)


def get_query_embedder(settings):
    profile = EmbeddingProfile(settings.embedding_model, settings.embedding_dimensions, settings.embedding_version)
    if settings.embedding_provider == 'none':
        return UnavailableQueryEmbedder(profile)
    if settings.embedding_provider != 'onnx_e5' or not settings.embedding_local_model_dir:
        raise APIError(503, 'embedding_unavailable', 'Chưa cấu hình đường dẫn model ONNX local.')
    directory = Path(settings.embedding_local_model_dir)
    if not directory.is_absolute():
        directory = Path(__file__).resolve().parents[3]/directory
    return _configured_local(str(directory.resolve()), profile.model, profile.dimensions, profile.version,
                             settings.embedding_cpu_threads)
