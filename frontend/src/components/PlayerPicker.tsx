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

  const selectable = list.filter((c) => c.player_id != null);
  return (
    <div className="picker">
      <div className="panel">
        <h2>Chọn nhân vật</h2>
        <ul className="list">
          {selectable.map((c) => (
            <li key={c.id}>
              <button onClick={() => setPlayerId(c.player_id)}>
                {c.name} (cấp {c.level})
              </button>
            </li>
          ))}
        </ul>
        <h3>Tạo mới</h3>
        <div className="row">
          <input value={name} placeholder="Tên" onChange={(e) => setName(e.target.value)} />
          <select value={background} onChange={(e) => setBackground(e.target.value)}>
            <option value="binh_dan">Bình dân</option>
            <option value="thu_sinh">Thư sinh</option>
            <option value="quan_nhan">Quân nhân</option>
            <option value="thuong_nhan">Thương nhân</option>
            <option value="gia_dinh_sa_sut">Gia đình sa sút</option>
          </select>
          <button onClick={create}>Tạo</button>
        </div>
      </div>
    </div>
  );
}