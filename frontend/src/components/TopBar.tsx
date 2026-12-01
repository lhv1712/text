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
    alert("Đã lưu trò chơi.");
  };

  const load = async () => {
    if (playerId == null) return;
    await apiFetch(`/characters/${playerId}/load`, { method: "POST" });
    await refreshCharacter();
    alert("Đã tải trò chơi.");
  };

  const shutdown = async () => {
    if (!confirm("Tắt game và đóng tiến trình?")) return;
    try {
      await apiFetch("/shutdown", { method: "POST" });
    } catch {
      /* server may close before responding */
    }
    document.body.innerHTML =
      '<div style="display:flex;height:100vh;align-items:center;justify-content:center;font-family:system-ui;color:#888">Đã tắt game. Bạn có thể đóng cửa sổ này.</div>';
    setTimeout(() => window.close(), 500);
  };

  return (
    <header className="topbar">
      <div className="brand">Thiên Hà Kiều Hùng</div>
      <div className="clock">
        Ngày {clock?.world_day ?? "?"} · Giờ {clock?.world_time ?? "?"}
      </div>
      <div className="spacer" />
      <div className="player">
        {character ? character.name : "Chưa chọn nhân vật"}
      </div>
      <button onClick={save} disabled={playerId == null}>
        Lưu
      </button>
      <button onClick={load} disabled={playerId == null}>
        Tải
      </button>
      <button onClick={onOpenSettings}>Cài đặt</button>
      <button onClick={shutdown} className="danger">Tắt game</button>
    </header>
  );
}