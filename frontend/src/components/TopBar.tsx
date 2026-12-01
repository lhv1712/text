import { useGame } from "../context/GameContext";
import { apiFetch } from "../api/client";

export function TopBar({ onOpenSettings }: { onOpenSettings: () => void }) {
  const { playerId, character, clock, refreshCharacter } = useGame();

  const save = async () => {
    if (playerId == null) return;
    await apiFetch(`/characters/${playerId}/save`, {
      method: "POST",
      body: JSON.stringify({ name: "autosave" }),
    });
    alert("Da luu game.");
  };

  const load = async () => {
    if (playerId == null) return;
    await apiFetch(`/characters/${playerId}/load`, { method: "POST" });
    await refreshCharacter();
    alert("Da tai game.");
  };

  return (
    <header className="topbar">
      <div className="brand">Thien Ha Kieu Hung</div>
      <div className="clock">
        Ngay {clock?.world_day ?? "?"} · Gio {clock?.world_time ?? "?"}
      </div>
      <div className="spacer" />
      <div className="player">
        {character ? character.name : "Chua chon nhan vat"}
      </div>
      <button onClick={save} disabled={playerId == null}>
        Luu
      </button>
      <button onClick={load} disabled={playerId == null}>
        Tai
      </button>
      <button onClick={onOpenSettings}>Cai dat</button>
    </header>
  );
}