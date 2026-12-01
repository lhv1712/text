import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { apiFetch } from "../api/client";

export type Settings = {
  theme: "light" | "dark";
  textSize: number;
  aiMaxTokens: number;
};

const DEFAULT_SETTINGS: Settings = {
  theme: "dark",
  textSize: 16,
  aiMaxTokens: 256,
};

type GameState = {
  playerId: number | null;
  setPlayerId: (id: number | null) => void;
  character: any | null;
  clock: { world_day: number; world_time: number } | null;
  settings: Settings;
  setSettings: (s: Settings) => void;
  refreshCharacter: () => Promise<void>;
  refreshClock: () => Promise<void>;
};

const GameContext = createContext<GameState | undefined>(undefined);

export function GameProvider({ children }: { children: ReactNode }) {
  const [playerId, setPlayerId] = useState<number | null>(null);
  const [character, setCharacter] = useState<any | null>(null);
  const [clock, setClock] = useState<GameState["clock"]>(null);
  const [settings, setSettingsState] = useState<Settings>(() => {
    try {
      const raw = localStorage.getItem("settings");
      return raw ? { ...DEFAULT_SETTINGS, ...JSON.parse(raw) } : DEFAULT_SETTINGS;
    } catch {
      return DEFAULT_SETTINGS;
    }
  });

  const setSettings = useCallback((s: Settings) => {
    setSettingsState(s);
    localStorage.setItem("settings", JSON.stringify(s));
  }, []);

  const refreshCharacter = useCallback(async () => {
    if (playerId == null) return;
    const data = await apiFetch(`/characters/${playerId}`);
    setCharacter(data);
  }, [playerId]);

  const refreshClock = useCallback(async () => {
    if (playerId == null) return;
    const data = await apiFetch(`/world/clock?player_id=${playerId}`);
    setClock(data);
  }, [playerId]);

  useEffect(() => {
    refreshCharacter();
    refreshClock();
  }, [refreshCharacter, refreshClock]);

  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme;
    document.documentElement.style.fontSize = `${settings.textSize}px`;
  }, [settings]);

  const value = useMemo(
    () => ({
      playerId,
      setPlayerId,
      character,
      clock,
      settings,
      setSettings,
      refreshCharacter,
      refreshClock,
    }),
    [playerId, character, clock, settings, setSettings, refreshCharacter, refreshClock],
  );

  return <GameContext.Provider value={value}>{children}</GameContext.Provider>;
}

export function useGame(): GameState {
  const ctx = useContext(GameContext);
  if (!ctx) throw new Error("useGame must be used within GameProvider");
  return ctx;
}