"""Khởi động backend với model embedding như trên Render rồi in RAM đã dùng (chỉ Linux).

Không cần database hay khoá AI. CI chạy script này trong container giới hạn 512 MB:
vượt mức thì container bị dừng và CI báo lỗi.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys

os.environ.setdefault('PYTHON_DOTENV_DISABLED', '1')
os.environ.setdefault('JWT_SECRET', 'chi-dung-de-do-bo-nho-khong-phai-khoa-that')
os.environ.setdefault('DATABASE_URL', '')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient
from google import genai

from app.core.config import get_settings
from app.main import app
from app.services.local_embedding import get_query_embedder
from app.services.study_corpus import LocalStudyCorpus


def main() -> None:
    assert get_settings().embedding_provider == 'onnx_e5', 'Chưa bật EMBEDDING_PROVIDER=onnx_e5'
    with TestClient(app) as client:  # lifespan nạp model giống lúc khởi động thật
        assert client.get('/health').status_code == 200
        kept = genai.Client(api_key='x'), LocalStudyCorpus()
        encoder = get_query_embedder(get_settings())
        questions = [f'Câu hỏi số {number}: em dùng chuột và bàn phím thế nào cho đúng?' for number in range(40)]
        with ThreadPoolExecutor(8) as students:  # 8 em hỏi cùng lúc
            vectors = list(students.map(encoder.embed_query, questions + ['máy tính ' * 240]))
        assert len(vectors) == 41
        assert kept
    status = Path('/proc/self/status').read_text(encoding='ascii')
    print('\n'.join(line for line in status.splitlines() if line.startswith(('VmHWM', 'VmRSS'))))


if __name__ == '__main__':
    main()
