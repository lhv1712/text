# Thien Ha Kieu Hung – Open World AI RPG

Game RPG the gioi mo, nhan vat tu tao xuyen kho, tuong tac bang ngon ngu tu nhien, NPC co tri nho va the gioi tu van dong. Hoat toan bo local, khong can Internet.

## Kien truc
- Local-first, choi duoc offline
- Backend: Python + FastAPI
- Frontend: HTML + CSS + JavaScript
- Co so du lieu: SQLite
- AI Runtime: llama.cpp + Vulkan + Qwen2.5-3B-Instruct GGUF Q4_K_M
- Game Engine la nguon du lieu co thuan duy nhat

## Cau truc thu muc
```
backend/     # API va Game Engine
frontend/    # Giao dien web
data/        # Du lieu the gioi (canonical, generated, templates)
models/      # Model AI local
saves/       # Luu tro choi
tests/       # Kiem thu
docs/        # Tai liu
```

## Cai dat va chay

### 1. Clone repository
```powershell
git clone <repository-url>
cd text-v2
```

### 2. Tao moit truong Python
```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Cau hinh moit truong
```powershell
copy .env.example .env
```
Chinh sua `.env` neu can thiet.

### 4. Chay backend
```powershell
uvicorn backend.main:app --reload
```

### 5. Mo frontend
Mo `frontend/index.html` trinh duyet hoac phuc vu qua static file server.

### 6. Kiem tra API
Truy cap `http://127.0.0.1:8000/health` se tra ve `{"status": "ok"}`.

## Tai liu lien quan
- `ARCHITECTURE.md` – kien truc tong the
- `plan.txt` – ke hoach trien khai chi tiet
