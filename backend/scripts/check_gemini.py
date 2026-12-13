"""Kiểm tra nhanh kết nối Gemini bằng ĐÚNG cấu hình của backend (đọc backend/.env).

Chạy từ thư mục backend (đã kích hoạt venv):   python scripts/check_gemini.py
Script không in khóa API. Nó cho biết lỗi nằm ở: mạng / khóa / tên model / độ trễ (thinking).
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

HOST = 'generativelanguage.googleapis.com'


def step(title):
    print(f'\n=== {title}')


def main() -> int:
    # Cho phép chạy khi .env còn giá trị cũ không hợp lệ (vd ACCESS_TOKEN_MINUTES>60).
    os.environ.setdefault('ACCESS_TOKEN_MINUTES', '30')
    from app.core.config import get_settings
    s = get_settings()
    key, model = s.gemini_api_key, s.gemini_model
    import google.genai as genai_pkg
    from google import genai
    from google.genai import types
    print(f'python={sys.version.split()[0]}  google-genai={genai_pkg.__version__}')
    print(f'TUTOR_PROVIDER={s.tutor_provider}  GEMINI_MODEL={model!r}  key={"(trống!)" if not key else key[:3] + "…(" + str(len(key)) + " ký tự)"}')
    proxies = [k for k in ('HTTPS_PROXY', 'HTTP_PROXY', 'ALL_PROXY', 'https_proxy', 'http_proxy') if os.getenv(k)]
    print('biến môi trường proxy đang đặt:', proxies or 'không có')
    if not key or not model:
        print('THIẾU GEMINI_API_KEY hoặc GEMINI_MODEL trong backend/.env')
        return 1

    step('1) DNS + TCP tới Gemini API')
    try:
        t = time.monotonic()
        infos = socket.getaddrinfo(HOST, 443, type=socket.SOCK_STREAM)
        print(f'DNS ok {time.monotonic() - t:.1f}s:', sorted({('IPv6' if i[0] == socket.AF_INET6 else 'IPv4') for i in infos}))
        t = time.monotonic()
        socket.create_connection((HOST, 443), timeout=10).close()
        print(f'TCP 443 ok {time.monotonic() - t:.1f}s')
    except Exception as exc:
        print(f'LỖI mạng: {type(exc).__name__}: {exc}\n→ máy/mạng đang chặn hoặc không tới được {HOST} (tường lửa, VPN, proxy trường/công ty?).')
        return 2

    def client(timeout_s):
        return genai.Client(api_key=key, vertexai=False,
                            http_options=types.HttpOptions(api_version='v1beta', timeout=timeout_s * 1000,
                                                           retry_options=types.HttpRetryOptions(attempts=1)))

    step('2) Khóa API + danh sách model')
    try:
        t = time.monotonic()
        with client(30) as c:
            names = [m.name for m in c.models.list(config={'page_size': 100})]
        print(f'khóa hợp lệ ({time.monotonic() - t:.1f}s), thấy {len(names)} model; model của bạn có trong danh sách:',
              any(n.endswith('/' + model) for n in names))
        print('một vài model flash:', [n.split('/')[-1] for n in names if 'flash' in n][:8])
    except Exception as exc:
        print(f'LỖI: {type(exc).__name__}: {str(exc).replace(key, "***")[:400]}')
        print('→ 401/403: khóa sai/không hợp lệ cho Gemini API; timeout: mạng chậm/bị chặn.')

    def generate(label, **cfg):
        from app.tutor_mock.provider import ProviderOutput
        from app.tutor_mock.gemini_provider import _free_chat_system_instruction
        payload = {'mode': 'free_chat', 'action': 'chat', 'user_text': 'Máy tính gồm những bộ phận nào?', 'knowledge': [], 'history': []}
        config = types.GenerateContentConfig(
            system_instruction=_free_chat_system_instruction(), response_mime_type='application/json',
            response_json_schema=ProviderOutput.model_json_schema(), candidate_count=1, max_output_tokens=2048, **cfg)
        t = time.monotonic()
        try:
            with client(60) as c:
                r = c.models.generate_content(model=model, contents=json.dumps(payload, ensure_ascii=False), config=config)
            cand = r.candidates[0] if r.candidates else None
            u = r.usage_metadata
            print(f'[{label}] {time.monotonic() - t:.1f}s  finish={cand.finish_reason if cand else None}  '
                  f'thought_tokens={getattr(u, "thoughts_token_count", None)}  output_tokens={getattr(u, "candidates_token_count", None)}')
            print('   trả lời:', (r.text or '')[:200].replace('\n', ' '))
        except Exception as exc:
            print(f'[{label}] LỖI sau {time.monotonic() - t:.1f}s: {type(exc).__name__}: {str(exc).replace(key, "***")[:400]}')

    step('3) Gọi model như backend (tối đa 60s)')
    try:
        generate('mặc định')
        generate('tắt thinking (thinking_budget=0)', thinking_config=types.ThinkingConfig(thinking_budget=0))
    except Exception as exc:  # ví dụ thiếu thư mục data_pipeline/Prompt_Socratic
        print(f'LỖI chuẩn bị: {type(exc).__name__}: {exc}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
