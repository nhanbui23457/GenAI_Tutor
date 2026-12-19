"""Tạo bản nén của model multilingual-e5-small cho máy chủ ít RAM (Render Free 512 MB).

Tải đúng các tệp công khai đã ghim trong e5_base_bundle.json (không cần tài khoản), đổi bảng
từ vựng 250.037 x 384 từ float32 sang int8 theo từng dòng, rồi đối chiếu vector của bản nén
với bản gốc trước khi ghi gói. Phần tính toán còn lại của model giữ nguyên.

Chạy khi build Docker; chạy tay ở thư mục gốc repo:
    python backend/scripts/build_compact_e5.py --source <thư mục gói gốc, nếu đã có>
Cần: pip install -r backend/requirements-embedding.txt "onnx>=1.17,<2"
"""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'backend'), str(Path(__file__).resolve().parent)]

from app.services import local_embedding as local
from prepare_local_e5_bundle import SafeRedirect

BASE = Path(__file__).with_name('e5_base_bundle.json')
OUTPUT = ROOT/'backend/models/multilingual-e5-small-compact'
SENTENCEPIECE = 'sentencepiece.bpe.model'
SENTENCEPIECE_SHA256 = 'cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865'
VOCABULARY = [250037, 384]
MIN_COSINE = 0.999
SAMPLES = (
    'Chuột máy tính dùng để làm gì ạ?',
    'Vì sao thân máy được gọi là bộ não của máy tính?',
    'Em nên ngồi như thế nào khi dùng máy tính?',
    'Phần cứng và phần mềm khác nhau như thế nào?',
    'Cây thư mục là gì? Cách tạo thư mục mới trong ổ đĩa D:',
    'vi sao k nen cham tay vao o dien 😀 © 2026 — “thử” 100%',
    'Nháy đúp chuột: Nhấn nhanh nút chuột trái hai lần rồi thả ngón tay ra ngay. ' * 8,
)


def download(url: str, destination: Path, expected_sha: str) -> None:
    request = Request(url, headers={'User-Agent': 'GenAI-Tutor-model-build'})
    with build_opener(SafeRedirect()).open(request, timeout=120) as response, destination.open('wb') as handle:
        shutil.copyfileobj(response, handle, 1024*1024)
    if local.file_sha(destination) != expected_sha:
        raise ValueError(f'{destination.name}: sha256 không khớp')


def compact_model(source: Path, destination: Path) -> None:
    """Gather(float32) -> Gather(int8) * Gather(hệ số của dòng)."""
    import numpy as np
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    model = onnx.load(str(source))
    graph = model.graph
    table = next(item for item in graph.initializer if list(item.dims) == VOCABULARY)
    readers = [node for node in graph.node if table.name in node.input]
    if len(readers) != 1 or readers[0].op_type != 'Gather':
        raise ValueError('Model gốc không có đúng một bước tra bảng từ vựng')
    gather, position = readers[0], list(graph.node).index(readers[0])
    weights = numpy_helper.to_array(table)
    scale = np.abs(weights).max(axis=1, keepdims=True) / 127
    scale[scale == 0] = 1
    ids, output = gather.input[1], gather.output[0]
    graph.initializer.remove(table)
    graph.node.remove(gather)
    graph.initializer.extend([
        numpy_helper.from_array(np.round(weights/scale).astype(np.int8), 'vocab_int8'),
        numpy_helper.from_array(scale.astype(np.float32), 'vocab_scale')])
    nodes = [helper.make_node('Gather', ['vocab_int8', ids], ['vocab_row_int8']),
             helper.make_node('Cast', ['vocab_row_int8'], ['vocab_row'], to=TensorProto.FLOAT),
             helper.make_node('Gather', ['vocab_scale', ids], ['vocab_row_scale']),
             helper.make_node('Mul', ['vocab_row', 'vocab_row_scale'], [output])]
    for node in reversed(nodes):
        graph.node.insert(position, node)
    onnx.checker.check_model(model)
    # Trọng số để riêng một tệp thì lúc chạy được đọc thẳng từ đĩa thay vì chép vào RAM.
    onnx.save(model, str(destination), save_as_external_data=True, all_tensors_to_one_file=True,
              location=destination.name+'.data', size_threshold=1024)


def lowest_cosine(original: Path, compact: Path) -> float:
    """So hai gói qua đúng lớp backend dùng, nên kiểm luôn cả phần tách từ."""
    bundles = [local.inspect_bundle(path) for path in (original, compact)]
    if bundles[0].profile != bundles[1].profile:
        raise ValueError('Phiên bản embedding của bản nén khác bản gốc')
    vectors = []
    for bundle in bundles:
        encoder = local.LocalE5Embedder(bundle, bundle.profile)
        vectors.append([encoder.embed_query(text) for text in SAMPLES] + encoder.embed_documents(list(SAMPLES)))
    return min(sum(a*b for a, b in zip(x, y)) for x, y in zip(*vectors))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', type=Path, help='thư mục gói gốc đã tải (có embedding_bundle.json)')
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args(argv)
    if args.output.exists():
        raise ValueError(f'{args.output} đã có, không ghi đè')
    base = json.loads(BASE.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent, prefix='.e5-build-') as temporary:
        original = args.source or Path(temporary)/'original'
        if args.source is None:
            original.mkdir()
            for name in local.FILES:
                download(base['upstream_files'][name]['resolve_url'], original/name, base['files'][name])
            shutil.copyfile(BASE, original/'embedding_bundle.json')
        if local.inspect_bundle(original).manifest != base:
            raise ValueError('Gói gốc khác e5_base_bundle.json')
        compact = Path(temporary)/'compact'
        compact.mkdir()
        download(f"https://huggingface.co/{base['model_id']}/resolve/{base['source_revision']}/{SENTENCEPIECE}",
                 compact/SENTENCEPIECE, SENTENCEPIECE_SHA256)
        compact_model(original/'model.onnx', compact/'model.onnx')
        shutil.copyfile(original/'config.json', compact/'config.json')
        manifest = {'compact_format': local.COMPACT_FORMAT, 'base': base,
                    'files': {name: local.file_sha(compact/name) for name in local.COMPACT_FILES}}
        (compact/'embedding_bundle.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        cosine = lowest_cosine(original, compact)
        if cosine < MIN_COSINE:
            raise ValueError(f'Bản nén lệch bản gốc: cosine thấp nhất {cosine:.5f}')
        compact.replace(args.output)
    profile = local.inspect_bundle(args.output).profile
    print(json.dumps({'output': str(args.output), 'model_mb': round((args.output/'model.onnx.data').stat().st_size/1e6),
                      'lowest_cosine': round(cosine, 6), 'embedding_version': profile.version}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
