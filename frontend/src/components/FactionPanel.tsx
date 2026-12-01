import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { useGame } from "../context/GameContext";
import { apiFetch } from "../api/client";

export function FactionPanel() {
  const { playerId } = useGame();
  const { data, reload } = useApi<any[]>("/factions");
  const [a, setA] = useState<number | null>(null);
  const [b, setB] = useState<number | null>(null);
  const rel = useApi<any>(a != null && b != null ? `/factions/relations?a=${a}&b=${b}` : null);

  const act = async (path: string) => {
    if (a == null || b == null) return;
    try {
      await apiFetch(path, { method: "POST", body: JSON.stringify({ target_id: b }) });
      rel.reload();
      reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  const factions = data || [];
  return (
    <div className="panel">
      <h2>The Luc</h2>
      <div className="row">
        <select value={a ?? ""} onChange={(e) => setA(Number(e.target.value))}>
          <option value="">Chon A</option>
          {factions.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>
        <select value={b ?? ""} onChange={(e) => setB(Number(e.target.value))}>
          <option value="">Chon B</option>
          {factions.map((f) => (
            <option key={f.id} value={f.id}>
              {f.name}
            </option>
          ))}
        </select>
      </div>
      {rel.data ? (
        <p>
          Quan he: <strong>{rel.data.relation_type}</strong> ({rel.data.value})
        </p>
      ) : null}
      <div className="row">
        <button disabled={a == null} onClick={() => act(`/factions/${a}/war`)}>Chien</button>
        <button disabled={a == null} onClick={() => act(`/factions/${a}/peace`)}>Hoa</button>
        <button disabled={a == null} onClick={() => act(`/factions/${a}/alliance`)}>Lien minh</button>
        <button disabled={a == null} onClick={() => act(`/factions/${a}/break-alliance`)}>Bo lien minh</button>
      </div>
      <ul className="list">
        {factions.map((f) => (
          <li key={f.id}>
            {f.name} <span className="muted">(lanh dao: {f.leader_id ?? "?"})</span>
          </li>
        ))}
      </ul>
      {playerId != null ? <Reputation playerId={playerId} factions={factions} /> : null}
    </div>
  );
}

function Reputation({ playerId, factions }: { playerId: number; factions: any[] }) {
  const [fid, setFid] = useState<number | null>(null);
  const rep = useApi<any>(fid != null ? `/factions/${fid}/reputation/${playerId}` : null);
  return (
    <div>
      <h3>Danh vong</h3>
      <select value={fid ?? ""} onChange={(e) => setFid(Number(e.target.value))}>
        <option value="">Chon the luc</option>
        {factions.map((f) => (
          <option key={f.id} value={f.id}>
            {f.name}
          </option>
        ))}
      </select>
      {rep.data ? <p>Diem: {rep.data.value}</p> : null}
    </div>
  );
}