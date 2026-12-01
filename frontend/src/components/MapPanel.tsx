import { useApi } from "../hooks/useApi";
import { useGame } from "../context/GameContext";
import { apiFetch } from "../api/client";

const LOCATION_TYPE_LABELS: Record<string, string> = {
  city: "thành",
  town: "thị trấn",
  village: "làng",
  fort: "pháo đài",
};

export function MapPanel() {
  const { data, loading, error } = useApi<any>("/world/map");
  const { playerId, character, refreshClock } = useGame();

  const travel = async (locId: number) => {
    if (playerId == null) return;
    try {
      await apiFetch("/world/travel", {
        method: "POST",
        body: JSON.stringify({ player_id: playerId, to_location_id: locId }),
      });
      await refreshClock();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  if (loading) return <div className="panel">Đang tải bản đồ...</div>;
  if (error) return <div className="panel">Lỗi: {error}</div>;

  const current = character?.current_location_id;
  return (
    <div className="panel map-panel">
      <h2>Bản Đồ</h2>
      <div className="map-grid">
        {(data?.locations || []).map((loc: any) => (
          <button
            key={loc.id}
            className={"map-cell" + (loc.id === current ? " current" : "")}
            onClick={() => travel(loc.id)}
          >
            <strong>{loc.name}</strong>
            <small>
              {LOCATION_TYPE_LABELS[loc.location_type] || loc.location_type} ({loc.x},{loc.y})
            </small>
            {loc.owner_faction_id ? <em>có chủ</em> : null}
          </button>
        ))}
      </div>
    </div>
  );
}