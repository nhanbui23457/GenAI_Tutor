BEGIN;

-- Ảnh trang SGK và hình đề/lời giải Vở bài tập, chụp sẵn từ PDF gốc
-- (scripts/upload_source_images.py). Backend dùng các ảnh này khi máy chạy
-- không có thư mục PDF, ví dụ Render. key ghi kèm sha256 của PDF nên ảnh của
-- bản PDF khác không bao giờ bị dùng nhầm.
CREATE TABLE public.source_images (
    key text PRIMARY KEY CHECK (key ~ '^(sgk|vbt):[0-9a-f]{64}:[0-9.:]+$' AND length(key) <= 200),
    media_type text NOT NULL CHECK (media_type IN ('image/jpeg', 'image/png')),
    data bytea NOT NULL CHECK (octet_length(data) BETWEEN 1 AND 8000000),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Lời giải VBT nằm ở đây: chỉ FastAPI được đọc, không qua Supabase Data API (giống 011).
REVOKE ALL ON TABLE public.source_images FROM PUBLIC, anon, authenticated;
ALTER TABLE public.source_images ENABLE ROW LEVEL SECURITY;

COMMIT;
