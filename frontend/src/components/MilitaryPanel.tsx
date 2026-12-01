import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { apiFetch } from "../api/client";

const WINNER_LABELS: Record<string, string> = {
  attacker: "bên tấn công",
  defender: "bên phòng thủ",
};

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
      alert(`Kết quả: ${WINNER_LABELS[res.winner] || res.winner} (tổn thất tấn công ${res.attacker_losses}, tổn thất phòng thủ ${res.defender_losses})`);
      armies.reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  return (
    <div className="panel">
      <h2>Quân Sự</h2>
      <div className="row">
        <select value={attacker ?? ""} onChange={(e) => setAttacker(Number(e.target.value))}>
          <option value="">Chọn quân A</option>
          {(armies.data || []).map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} ({a.size})
            </option>
          ))}
        </select>
        <select value={defender ?? ""} onChange={(e) => setDefender(Number(e.target.value))}>
          <option value="">Chọn quân B</option>
          {(armies.data || []).map((a) => (
            <option key={a.id} value={a.id}>
              #{a.id} ({a.size})
            </option>
          ))}
        </select>
        <button disabled={attacker == null || defender == null} onClick={battle}>Giao chiến</button>
      </div>
      <h3>Loại binh</h3>
      <ul className="list">
        {(troops.data || []).map((t) => (
          <li key={t.id}>
            {t.name} <span className="muted">công {t.attack} thủ {t.defense}</span>
          </li>
        ))}
      </ul>
      <h3>Quân đội</h3>
      <ul className="list">
        {(armies.data || []).map((a) => (
          <li key={a.id}>
            #{a.id} · {a.size} quân · tinh thần {a.morale}
          </li>
        ))}
      </ul>
    </div>
  );
}