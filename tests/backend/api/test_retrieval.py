"""Truy xuất kiến thức (POST /retrieval) (BE-RT-*).

Truy xuất thật cần model embedding cục bộ (EMBEDDING_PROVIDER=onnx_e5 + EMBEDDING_LOCAL_MODEL_DIR).
Môi trường test không có model, nên ở đây chỉ kiểm tra hợp đồng API. Phần lõi (xếp hạng, lọc
nội dung đã duyệt, chống lộ dữ liệu) được test ở tests/backend/modules/retrieval (201 test).
"""
from support.fixtures import API

URL = f"{API}/retrieval"


def test_be_rt_01_requires_login(client):
    assert client.post(URL, json={"question": "Chuột dùng để làm gì?"}).status_code == 401


def test_be_rt_02_validates_query(client, student):
    for body in ({"question": ""}, {"question": "   "}, {"question": "x", "grade_level": 6},
                 {"question": "x", "series_code": "ABC"}, {"question": "x", "limit": 21},
                 {"question": "x", "lesson_code": "có dấu"}, {"question": "x", "extra": 1}):
        assert client.post(URL, headers=student.headers, json=body).status_code == 422, body


def test_be_rt_03_without_embedding_model_is_unavailable(client, student):
    response = client.post(URL, headers=student.headers,
                           json={"question": "Chuột dùng để làm gì?", "grade_level": 3, "series_code": "CD"})
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "embedding_unavailable"
    assert response.headers["Cache-Control"] == "no-store"
