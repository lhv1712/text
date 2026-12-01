# Kien Truc Du An – Thien Ha Kieu Hung

## Tong quan
Du an la mot game RPG the gioi mo, local-first, choi duoc khong can Internet. Kien tro dung voi mot Game Engine local va mot model AI local (llama.cpp + Qwen2.5-3B GGUF Q4_K_M) xu ly tuong tac va ke chuyen.

## Ngon ngu va framework
- Backend: Python + FastAPI
- Frontend: HTML + CSS + JavaScript (vanilla)
- Co so du lieu: SQLite
- AI Runtime: llama.cpp + Vulkan
- Model: Qwen2.5-3B-Instruct GGUF Q4_K_M

## Cau truc thu muc
```
text-v2/
├── backend/        # FastAPI API va Game Engine
│   ├── api/        # Route API
│   ├── core/       # Cau hinh, logging, xu ly loi
│   ├── engine/     # Game Engine (nguon du lieu co thuan duy nhat)
│   ├── ai/         # Tich hop llama.cpp, prompt
│   ├── world/      # He thong the gioi, ban do, vach quyen
│   ├── quests/     # He thong nhiem vu
│   ├── systems/    # He thong game khac (kinh te, chinh tri, dich tranh...)
│   ├── database/   # Schema, migration, truy van SQLite
│   └── main.py     # Diem vao ung dung
├── frontend/       # Giao dien web
│   ├── index.html
│   ├── css/
│   ├── js/
│   └── assets/
├── data/           # Du lieu the gioi
│   ├── canonical/  # Du lieu nguyen tac (tham chieu)
│   ├── generated/  # Du lieu sinh boi AI/he thong
│   └── templates/  # Mau du lieu
├── models/         # Model AI local (GGUF)
├── saves/          # Luu tro choi
├── tests/          # Unit test va integration test
├── docs/           # Tai liu kiem tra
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── ARCHITECTURE.md
```

## Nguyen tac thiet ke
1. The gioi phai hoat dong doc lap voi nguoi choi.
2. Game Engine la nguon du lieu co thuan duy nhat (Source of Truth). AI chi phan tich, de xuat va dien giai.
3. AI khong duoc truc tiep sua co so du lieu.
4. Moi ket qua AI phai duoc kiem tra bang code truoc khi ap dung.
5. Tat ca du lieu game duoc luu trong SQLite.
6. Game phai hoat duoc khi khong co Internet. Cloud API chi la tu chon du phuong.
7. Khong luu API key hoac du lieu nhan cam o frontend.
8. Co schema version va migration khi thay doi cau truc co so du lieu.
9. Co backup va phuc hoi save game.

## Luong xu ly AI Game Master
1. Nhan lenh nguoi choi.
2. Phan tich y dinh.
3. Truy xuat du lieu lien quan.
4. Gui context den model.
5. Nhan ket qua JSON.
6. Validate du lieu.
7. Game Engine kiem tra luat.
8. Ap dung transaction.
9. Ghi nhat ky.
10. AI tao loi ke tu ket qua da xac nhan.
11. Tra ket qua ve frontend.

## He thong NPC & Tri nho (Phase 7)
- `npc_profiles`: personality (JSON trait->score), summary, current_goal_id.
- `npc_goals`: muc tieu rieng cua NPC (goal_type, priority, status).
- `npc_schedules`: lich hoat dong theo gio (start_hour, end_hour, location_id, activity, day_of_week).
- `npc_memory`: tri nho ngan/dai han (`memory_type` short|long), `importance`, `location_id`, `participant_ids`, `decay_at_day`, `promoted`.
- Vong doi tri nho: ghi moi -> short-term; importance cao hoac lap lai -> promote sang long-term; short-term thap quan trong het han -> prune.
- Nhan thuc (perception): NPC chi ghi nho su kien khi cung dia diem (location co-presence) hoac la nguoi tham gia truc tiep. `retrieve_memories` chi tra ve nhung gi NPC da chung kien.
- Hoi thoai: AI sinh JSON (`reply`, `reveals`, `attitude_delta`); code validate `reveals` thuoc tap ky uc da lay, clamp `attitude_delta`, ap dung quan he; fallback template khi AI loi (RULE-06).
- Hanh dong doc lap (P7-12): quy tac xac dinh theo lich/muc tieu, khong goi AI.
- Quan he/thai do: bang `relationships` (type `attitude`), bien do [-100, 100].

## Quest Engine (Phase 8)
- `quests`: dinh nghia (name, description, quest_type, is_active) + JSON
  `objectives` (template), `prerequisites`, `rewards`, `failure_conditions`, `branches`, `time_window`.
- `quest_instances`: phien nhiem vu (status active/completed/failed/abandoned, world_day_started/completed).
- `quest_objectives`: objective_type (reach_location/talk/kill/collect/survive/flag),
  target_id, required_count, current_count, objective_group (cacs nhom la lua chon any-of).
- Vong doi: accept (kiem tra prereq + time_window) -> progress objectives (code validate, cap) -> complete (ap dung rewards 1 lan, transaction) / fail / abandon.
- Failure: deadline_day, player_dead, target_dead, abandon (code danh gia).
- Branching: hoan thanh objective -> set world_state flags + unlock quest tiep theo.
- Generator: AI sinh draft JSON; code validate schema/references/rewards + dedup; chi luu qua create path. Fallback template khi AI loi.
- Game Engine la nguon du lieu; AI khong ghi DB truc tiep.

## Faction & Politics (Phase 9)
- `factions`: profile (name, description, leader_id, reputation) + `parent_id` (hierarchy vassal/overlord).
- `faction_relations`: quan he giua cac the luc (canonical a<b; alliance/hostility/war/neutral, value, world_day).
- `player_faction_reputation`: diem danh vong cua nguoi choi voi tung the luc, bien do [-100, 100].
- Territory: dung `locations.owner_faction_id`; assign/transfer co validate + ghi political event.
- Diplomacy (deterministic): declare_war, make_peace, propose_alliance, break_alliance, adjust_relations.
- Recruitment: 1 the luc/nhan vat; leader khong the roi (phai chuyen giao lanh dao); join/leave dieu chinh reputation.
- Political events: ghi vao `world_events` voi event_type='political'.
- Khong dung AI trong Phase 9; Game Engine la nguon du lieu.

## Economy & Inventory (Phase 10)
- `items`: catalog (name unique, item_type, base_price, weight, is_equipment, effects JSON).
- `player_inventory`: them `item_id` FK; `player_profiles.gold` la tien mang theo.
- `properties`, `businesses`: so huu nha/dat/cua hang va kinh doanh (income_per_day, tax_rate).
- `player_treasury`: kho bau (bank) tach khoi gold, co last_accrued_day.
- Market: gia xac dinh `base_price * location_modifier * day_factor(item, world_day)`; ban ~60%.
- Trade/Property/Business: code kiem tra gold/so luong truoc khi doi; transaction 1 lan.
- Tax: thu tren ban hang va thu nhap kinh doanh (sink). `accrue_economy` idempotent theo ngay.
- Khong dung AI; Game Engine la nguon du lieu.

## Combat & Military (Phase 11)
- `troop_types`: catalog (attack/defense/speed/cost/counter_vs).
- `armies`: faction, location, commander, size, morale, composition JSON.
- `campaigns` + `battles`: muon luoc; battle ghi winner/attacker_losses/defender_losses/world_day.
- `locations.defense`: phong thuy; siege giam defense, thanh cong thi chuyen owner_faction_id.
- Personal combat: deterministic seeded rounds; damage = f(STR, weapon, skill, armor, morale) * variance.
- Army power = Σ count*(attack+defense) * morale/100 * commander bonus.
- Casualties: `_apply_losses` giam size va composition ty le; morale giam moi round.
- AI chi de xuat chien thuat; Engine tinh ket qua (RULE-02/04/05). Khong dung AI trong Phase 11.

## World Simulator (Phase 12)
- `populations`: dan so theo location (size, growth_rate, last_updated_day).
- `simulate_day(db, day, seed)`: tick xac dinh theo ngay; thu tu scheduler -> NPC -> faction/political -> military -> economic -> population -> consistency.
- Scheduler: xu ly world_events (is_processed=0, world_day<=day) co gioi han; danh dau processed.
- NPC: dung `decide_npc_action` (khong goi AI tung NPC); di chuyen theo schedule.
- Faction/political: dieu chinh quan he, ghi political events.
- Military: army co war -> move + siege/battle (bounded).
- Economic: `accrue_economy` cho moi player.
- Population: tang/giam theo growth_rate + seed.
- Consistency: `check_consistency` tra ve danh sach loi (dangling refs).
- Last day luu o world_state key `last_simulated_day`. Khong dung AI (tru su kien quan trong, optional).

## Frontend (Phase 13)
- React 18 + Vite + TypeScript, khong build step rieng (Vite build -> `frontend/dist`).
- Cau truc: `src/api/client.ts` (fetch + SSE), `context/GameContext.tsx` (playerId, character, clock, settings), `hooks/useApi.ts`, `components/*` panels.
- Layout: CSS grid 1920x1080 (top bar, left character, center map, right tabs quest/faction/economy/military, bottom chat + timeline).
- Serving: dev Vite proxy `/api` -> FastAPI :8000; prod FastAPI mount `StaticFiles(frontend/dist, html=True)` tai `/` (sau routers).
- Backend glue: `GET /characters`, `GET /characters/{id}`, `POST /characters/{id}/load`, `GET /world/clock`, `GET /world/timeline`.
- Settings luu localStorage (theme, text size, AI max tokens). Khong dung mobile/account.

## Testing & Build (Phase 14)
- `pytest.ini`: testpaths=tests, -q, markers slow/ai.
- Tests: unit + integration + save/load + 30-day sim + offline (MockRuntime) + performance (30-day <30s, layout 1920x1080 static).
- AI tests dung MockRuntime mac dinh; `tests/benchmark_ai.py` optional real model.
- Build: `scripts/build.ps1|sh` (npm build frontend + compileall + pytest); run: `scripts/run.ps1|sh` (uvicorn phuc vu `frontend/dist`).
- MVP acceptance: `docs/MVP_ACCEPTANCE.md` map 13 test cases.

## Post-MVP (Phase 15)
- Content: `data/seed/*.json` + `scripts/seed.py` (idempotent upsert by name).
- Saves: `game_saves.save_version`; `save_character` writes `SAVE_VERSION`, `load_game` accepts legacy (0/missing) and rejects future versions.
- Version: `backend/core/version.py` (`APP_VERSION`, `SAVE_VERSION`); `GET /version`.
- Performance: simulator batches commits (NPC loop, economy accrual `commit=False`); 30-day <20s.
- Release: `docs/RELEASE.md`, `docs/CONTENT.md`.
