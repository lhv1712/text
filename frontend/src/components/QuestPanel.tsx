import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { useGame } from "../context/GameContext";
import { apiFetch } from "../api/client";

export function QuestPanel() {
  const { playerId } = useGame();
  const [tab, setTab] = useState<"available" | "active">("available");
  const q = useApi<any>(
    playerId == null
      ? null
      : tab === "available"
        ? `/quests/available?player_id=${playerId}`
        : `/quests/instances?player_id=${playerId}&status=active`,
  );

  const act = async (path: string, body?: any) => {
    try {
      await apiFetch(path, { method: "POST", body: body ? JSON.stringify(body) : undefined });
      q.reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  return (
    <div className="panel">
      <h2>Nhiem Vu</h2>
      <div className="tabs">
        <button className={tab === "available" ? "active" : ""} onClick={() => setTab("available")}>
          Co the nhan
        </button>
        <button className={tab === "active" ? "active" : ""} onClick={() => setTab("active")}>
          Dang lam
        </button>
      </div>
      {q.loading ? <p>Dang tai...</p> : null}
      {tab === "available"
        ? (q.data || []).map((quest: any) => (
            <div key={quest.id} className="card">
              <strong>{quest.name}</strong>
              <p className="muted">{quest.description}</p>
              <button
                disabled={playerId == null}
                onClick={() => act(`/quests/${quest.id}/accept`, { player_id: playerId })}
              >
                Nhan
              </button>
            </div>
          ))
        : (q.data || []).map((inst: any) => (
            <div key={inst.id} className="card">
              <strong>Phien #{inst.id}</strong>
              {(inst.objectives || []).map((o: any) => (
                <div key={o.id} className="objective">
                  <span>{o.objective_text}</span>
                  <span className="muted">
                    {o.current_count}/{o.required_count}
                  </span>
                  <button
                    onClick={() =>
                      act(`/quests/instances/${inst.id}/objectives/${o.id}/progress`, { delta: 1 })
                    }
                  >
                    +
                  </button>
                </div>
              ))}
              <div className="row">
                <button onClick={() => act(`/quests/instances/${inst.id}/complete`)}>Hoan thanh</button>
                <button onClick={() => act(`/quests/instances/${inst.id}/abandon`)}>Bo</button>
              </div>
            </div>
          ))}
      {q.error ? <p className="error">{q.error}</p> : null}
    </div>
  );
}