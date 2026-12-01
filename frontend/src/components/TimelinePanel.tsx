import { useApi } from "../hooks/useApi";
import { useGame } from "../context/GameContext";

export function TimelinePanel() {
  const { playerId } = useGame();
  const { data } = useApi<any[]>(
    playerId == null ? null : `/world/timeline?player_id=${playerId}`,
  );
  return (
    <div className="panel timeline-panel">
      <h2>Dòng thời gian</h2>
      <ul className="list">
        {(data || []).map((e) => (
          <li key={e.id}>
            <span className="muted">Ngày {e.world_day}</span> {e.description || e.name}
          </li>
        ))}
      </ul>
    </div>
  );
}