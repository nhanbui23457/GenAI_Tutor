import os

# Danh sách các thư mục con tạo ngay tại đây
FOLDERS = [
    "docs",
    "data_pipeline/raw_data",
    "data_pipeline/prompts",
    "data_pipeline/scripts",
    "backend/app/api",
    "backend/app/core",
    "backend/app/services",
    "backend/app/models",
    "frontend/public",
    "frontend/src/app",
    "frontend/src/components",
    "frontend/src/hooks",
]

# Danh sách file khởi tạo
FILES = {
    "README.md": "# GenAI_Tutor - AI Tutor System\n\nHệ thống Gia sư Thông minh tích hợp AI.\n",
    ".gitignore": """# Environment variables
.env
.env.local
*.env

# Python
__pycache__/
*.py[cod]
venv/
.venv/

# Node
node_modules/
.next/
out/

# Database / Vector local
*.db
*.sqlite3
chroma_data/
""",
    "data_pipeline/prompts/system_prompt.txt": "Bạn là AI Tutor giảng dạy theo phương pháp Socratic...",
    "backend/requirements.txt": "fastapi\nuvicorn\nlangchain\nchromadb\npython-dotenv\npydantic\n",
    "backend/.env.example": "OPENAI_API_KEY=your_key_here\nGEMINI_API_KEY=your_key_here\n",
    "frontend/.env.example": "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1\n",
}

def setup():
    # Tạo các thư mục
    for folder in FOLDERS:
        os.makedirs(folder, exist_ok=True)
        print(f"📁 Đã tạo thư mục: {folder}")

    # Tạo các file
    for path, content in FILES.items():
        if not os.path.exists(path):
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"📄 Đã tạo file:    {path}")

    print("\n✅ Đã tạo xong cấu trúc dự án ngay tại thư mục hiện tại!")

if __name__ == "__main__":
    setup()