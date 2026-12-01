# Frontend Design (Phase 13)

## Overview
Desktop (1920x1080) React 18 + Vite + TypeScript single-page game UI. Local single-player, no accounts. Vite dev proxy + FastAPI static production serving.

## Structure
```
frontend/
  package.json  vite.config.ts  tsconfig.json  index.html
  src/
    main.tsx  App.tsx  styles.css
    api/client.ts            (apiFetch + streamChat SSE)
    context/GameContext.tsx  (playerId, character, clock, settings)
    hooks/useApi.ts
    components/              TopBar, CharacterPanel, MapPanel, QuestPanel,
                             FactionPanel, EconomyPanel, MilitaryPanel,
                             ChatPanel, TimelinePanel, SettingsModal, PlayerPicker
```

## Layout (fixed grid)
- Row 1: TopBar (title, world clock, save/load, settings, player name).
- Row 2: left character (340px) · center map (1fr) · right tabbed panels (440px).
- Row 3: bottom chat (1fr) + timeline (360px).
- CSS variables for light/dark themes; `html[data-theme]` + root font size from settings.

## State
- `GameContext`: playerId (profile id), character, clock, settings (localStorage).
- `useApi(path)`: fetch/loading/error/reload.
- Panels call existing REST endpoints via `/api` base.

## API base & proxy
- Client base `/api`; Vite `server.proxy['/api']` → `http://127.0.0.1:8000` with rewrite removing `/api`.
- Prod: `vite build` → `frontend/dist`; FastAPI mounts `StaticFiles(dist, html=True)` at `/` after routers.

## Backend glue endpoints
- `GET /characters` list; `GET /characters/{id}`; `POST /characters/{id}/load`.
- `GET /world/clock?player_id=`; `GET /world/timeline?player_id=`.

## Panels
- Character: stats, attributes, skills, gold.
- Map: grid, current highlight, click to travel.
- Quest: available/active, accept/progress/complete/abandon.
- Faction: relation select + war/peace/alliance/break, reputation.
- Economy: item select, buy/sell, inventory, treasury deposit.
- Military: army select + battle, troop types, armies.
- Chat: SSE streaming via `/ai/stream`, `[DONE]` handling.
- Timeline: events list.
- Settings: theme, text size, AI max tokens (localStorage).

## Performance
- `contain: content` on panels; memoized map cells; minimal re-renders; no per-frame loops.

## Build
- `npm install` then `npm run build` (tsc --noEmit + vite build).
- Node requirement (portable Node used in dev if not installed).