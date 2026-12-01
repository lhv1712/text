import { useState } from "react";
import { useApi } from "../hooks/useApi";
import { useGame } from "../context/GameContext";
import { apiFetch } from "../api/client";

export function EconomyPanel() {
  const { playerId, character } = useGame();
  const items = useApi<any[]>("/economy/items");
  const inv = useApi<any[]>(playerId == null ? null : `/economy/inventory?player_id=${playerId}`);
  const treasury = useApi<any>(playerId == null ? null : `/economy/treasury?player_id=${playerId}`);
  const [itemId, setItemId] = useState<number | null>(null);
  const [count, setCount] = useState(1);
  const locId = character?.current_location_id ?? 1;

  const trade = async (kind: "buy" | "sell") => {
    if (playerId == null || itemId == null) return;
    try {
      await apiFetch(`/economy/${kind}`, {
        method: "POST",
        body: JSON.stringify({ player_id: playerId, item_id: itemId, location_id: locId, count, day: 1 }),
      });
      inv.reload();
      treasury.reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  const deposit = async (amount: number) => {
    if (playerId == null) return;
    try {
      await apiFetch("/economy/treasury/deposit", {
        method: "POST",
        body: JSON.stringify({ player_id: playerId, amount }),
      });
      inv.reload();
      treasury.reload();
    } catch (e) {
      alert((e as Error).message);
    }
  };

  return (
    <div className="panel">
      <h2>Kinh Tế</h2>
      <div className="row">
        <select value={itemId ?? ""} onChange={(e) => setItemId(Number(e.target.value))}>
          <option value="">Chọn vật phẩm</option>
          {(items.data || []).map((i) => (
            <option key={i.id} value={i.id}>
              {i.name} ({i.base_price})
            </option>
          ))}
        </select>
        <input
          type="number"
          min={1}
          value={count}
          onChange={(e) => setCount(Number(e.target.value))}
        />
        <button disabled={itemId == null} onClick={() => trade("buy")}>Mua</button>
        <button disabled={itemId == null} onClick={() => trade("sell")}>Bán</button>
      </div>
      <h3>Túi đồ</h3>
      <ul className="list">
        {(inv.data || []).map((r) => (
          <li key={r.id}>
            {r.item_name} x{r.quantity}
            {r.is_equipped ? " (trang bị)" : ""}
          </li>
        ))}
      </ul>
      <h3>Kho bạc</h3>
      <p>Số dư: {treasury.data?.balance ?? 0}</p>
      <div className="row">
        <button onClick={() => deposit(100)}>Gửi 100</button>
      </div>
    </div>
  );
}