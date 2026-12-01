import { useEffect, useState } from "react";
import { apiFetch } from "../api/client";
import { useGame } from "../context/GameContext";

export function PlayerPicker() {
  const { setPlayerId } = useGame();
  const [list, setList] = useState<any[]>([]);
  const [name, setName] = useState("");
  const [background, setBackground] = useState("binh_dan");

  useEffect(() => {
    apiFetch("/characters").then(setList).catch(() => setList([]));
  }, []);

  const create = async () => {
    if (!name.trim()) return;
    const res = await apiFetch("/characters", {
      method: "POST",
      body: JSON.stringify({ name, background }),
    });
    setPlayerId(res.player_id);
  };

  return (
    <div className="picker">
      <div className="panel">
        <h2>Chon nhan vat</h2>
        <ul className="list">
          {list.map((c) => (
            <li key={c.id}>
              <button onClick={() => setPlayerId(c.player_id)}>
                {c.name} (cap {c.level})
              </button>
            </li>
          ))}
        </ul>
        <h3>Tao moi</h3>
        <div className="row">
          <input value={name} placeholder="Ten" onChange={(e) => setName(e.target.value)} />
          <select value={background} onChange={(e) => setBackground(e.target.value)}>
            <option value="binh_dan">Binh dan</option>
            <option value="thu_sinh">Thu sinh</option>
            <option value="quan_nhan">Quan nhan</option>
            <option value="thuong_nhan">Thuong nhan</option>
            <option value="gia_dinh_sa_sut">Gia dinh sa sut</option>
          </select>
          <button onClick={create}>Tao</button>
        </div>
      </div>
    </div>
  );
}