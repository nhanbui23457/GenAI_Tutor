BEGIN;

-- Ảnh bài học do admin tải lên được lưu ngay trong PostgreSQL, để mọi backend
-- (máy từng thành viên, Render) cùng thấy một ảnh. Trước đây ảnh nằm trên ổ đĩa
-- của máy đã tải lên, còn database chỉ ghi tên file.
CREATE TABLE public.lesson_images (
    name text PRIMARY KEY
        CHECK (name ~ '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(png|jpg|webp)$'),
    content_type text NOT NULL CHECK (content_type IN ('image/png', 'image/jpeg', 'image/webp')),
    data bytea NOT NULL CHECK (octet_length(data) BETWEEN 1 AND 2000000),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Trình duyệt chỉ đọc ảnh qua FastAPI, không qua Supabase Data API (giống 011).
REVOKE ALL ON TABLE public.lesson_images FROM PUBLIC, anon, authenticated;
ALTER TABLE public.lesson_images ENABLE ROW LEVEL SECURITY;

COMMIT;
