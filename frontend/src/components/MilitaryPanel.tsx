import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { apiFetch } from "../api/client";

export function MilitaryPanel() {
  const armies = useApi<any[]>("/military/armies");
  const troops = useApi<any[]>("/military/troop-types");
  const [attacker, setAttacker] = useState<number | null>(null);
  const [defender, setDefender] = useState<number | null>(null);

  const battle = async () => {
    if (attacker == null || defender == null) return;
    try {
      const res = await apiFetch("/military/battles", {
        method: "POST",
        body: JSON.stringify({ attacker_army_id: attacker, defender_army_id: defender, day: 1 }),
      });
      alert(`Ket qua: ${res.winner} (attacker_losses ${res.attacker_losses}, defender_losses ${res.defender_losses})`);
      armies.reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  return (
    <div className="panel">
      <h2>Quan Su</h2>
      <div className="row">
        <select value={attacker ?? ""} onChange={(e) => setAttacker(Number(e.target.value))}>
          <option value="">Chon quan A</option>
          {(armies.data || []).map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} ({a.size})
            </option>
          ))}
        </select>
        <select value={defender ?? ""} onChange={(e) => setDefender(Number(e.target.value))}>
          <option value="">Chon quan B</option>
          {(armies.data || []).map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} ({a.size})
            </option>
          ))}
        </select>
        <button disabled={attacker == null || defender == null} onClick={battle}>Giao chien</button>
      </div>
      <h3>Loai binh</h3>
      <ul className="list">
        {(troops.data || []).map((t) => (
          <li key={t.id}>
            {t.name} <span className="muted">atk {t.attack} def {t.defense}</span>
          </li>
        ))}
      </ul>
      <h3>Quan doi</h3>
      <ul className="list">
        {(armies.data || []).map((a) => (
          <li key={a.id}>
            #{a.id} · {a.size} quan · morale {a.morale}
          </li>
        ))}
      </ul>
    </div>
  );
}