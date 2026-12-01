# Thien Ha Kieu Hung – Open World AI RPG

Game RPG the gioi mo, nhan vat tu tao xuyen kho, tuong tac bang ngon ngu tu nhien, NPC co tri nho va the gioi tu van dong. Hoat toan bo local, khong can Internet.

## Kien truc
- Local-first, choi duoc offline
- Backend: Python + FastAPI
- Frontend: React 18 + Vite + TypeScript
- Co so du lieu: SQLite
- AI Runtime: llama.cpp + Vulkan + Qwen2.5-3B-Instruct GGUF Q4_K_M (MockRuntime khi thieu model)
- Game Engine la nguon du lieu co thuan duy nhat

## Cau truc thu muc
```
backend/     # API va Game Engine
frontend/    # Giao dien React (Vite)
data/        # Du lieu the gioi (canonical, generated, templates)
models/      # Model AI local
saves/       # Luu tro choi
tests/       # Kiem thu
scripts/     # Build/run scripts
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

### 4. Build frontend (lan dau / sau khi sua UI)
```powershell
cd frontend
npm install
npm run build
cd ..
```
Hoac chay `scripts/build.ps1` (build + compile + test).

### 5. Chay backend (phuc vu ca API va frontend dist)
```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Hoac `scripts/run.ps1`. Mo `http://127.0.0.1:8000/`.

### 6. Che do dev (hot reload UI)
```powershell
# terminal 1: backend
uvicorn backend.main:app --reload
# terminal 2: frontend
cd frontend; npm run dev
```
Vite proxy `/api` -> `http://127.0.0.1:8000`.

### 7. Offline
Khong can model/Internet: `get_runtime()` tu dung MockRuntime; toan bo luong chay duoc.

### 8. Kiem tra API / test
- `http://127.0.0.1:8000/health` -> `{"status": "ok"}`
- `pytest` (hoac `python -m pytest`)

## Tai liu lien quan
- `ARCHITECTURE.md` – kien truc tong the
- `docs/TESTING.md` – huong dan test
- `docs/MVP_ACCEPTANCE.md` – nghiem thu MVP
- `plan.txt` – ke hoach trien khai chi tiet
