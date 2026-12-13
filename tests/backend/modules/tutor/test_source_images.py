"""Hình Vở bài tập lấy từ ảnh chụp sẵn khi máy không có PDF gốc, và chỉ trong trường hợp đó."""
import pytest

from app.core.errors import APIError
from app.services import source_images, workbook_sources

ASSET = {'pdf_source': {'path': 'Lop 3/B1.pdf', 'sha256': 'a' * 64}, 'region': [1, 36, 311.6, 565, 500.8]}


def test_region_key_is_stable_and_pinned_to_the_pdf():
    assert source_images.region_key('a' * 64, [1, 36, 311.6, 565, 500.8]) == 'vbt:' + 'a' * 64 + ':1:36:311.6:565:500.8'
    assert source_images.page_key('b' * 64, 4) == 'sgk:' + 'b' * 64 + ':4'


def test_missing_pdf_uses_stored_crop(monkeypatch):
    def missing(asset):
        raise APIError(503, 'workbook_source_unavailable', 'missing')
    monkeypatch.setattr(workbook_sources, '_source_image', missing)
    seen = []
    monkeypatch.setattr(source_images, 'get', lambda key: seen.append(key) or b'stored-png')
    assert workbook_sources.source_image(ASSET) == b'stored-png'
    assert seen == [source_images.region_key('a' * 64, ASSET['region'])]


def test_missing_pdf_without_stored_crop_keeps_original_error(monkeypatch):
    def missing(asset):
        raise APIError(503, 'workbook_source_unavailable', 'missing')
    monkeypatch.setattr(workbook_sources, '_source_image', missing)
    monkeypatch.setattr(source_images, 'get', lambda key: None)
    with pytest.raises(APIError) as error:
        workbook_sources.source_image(ASSET)
    assert error.value.code == 'workbook_source_unavailable'


@pytest.mark.parametrize('code', ['workbook_source_changed', 'workbook_image_missing'])
def test_changed_pdf_or_bad_path_never_falls_back(monkeypatch, code):
    def broken(asset):
        raise APIError(503, code, 'broken')
    monkeypatch.setattr(workbook_sources, '_source_image', broken)
    monkeypatch.setattr(source_images, 'get', lambda key: pytest.fail('must not read stored images'))
    with pytest.raises(APIError) as error:
        workbook_sources.source_image(ASSET)
    assert error.value.code == code


def test_store_reads_nothing_when_database_is_unavailable(monkeypatch):
    def unavailable():
        raise APIError(503, 'database_unavailable', 'no db')
    monkeypatch.setattr(source_images, 'get_connection', unavailable)
    assert source_images.get_many(['sgk:' + 'a' * 64 + ':1']) == {}
    assert source_images.stored_keys(['sgk:' + 'a' * 64 + ':1']) == set()
