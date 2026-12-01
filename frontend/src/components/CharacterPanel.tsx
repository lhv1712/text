import { useGame } from "../context/GameContext";

const BACKGROUND_LABELS: Record<string, string> = {
  binh_dan: "Bình dân",
  thu_sinh: "Thư sinh",
  quan_nhan: "Quân nhân",
  thuong_nhan: "Thương nhân",
  gia_dinh_sa_sut: "Gia đình sa sút",
};

const ATTR_LABELS: Record<string, string> = {
  STR: "Sức mạnh",
  INT: "Trí tuệ",
  POL: "Chính trị",
  CHA: "Duyên dáng",
  LEAD: "Lãnh đạo",
  WIS: "Khôn ngoan",
  LUCK: "May mắn",
};

export function CharacterPanel() {
  const { character } = useGame();
  if (!character) return <div className="panel">Chưa có nhân vật.</div>;

  const attrs = character.attributes || {};
  return (
    <div className="panel">
      <h2>{character.name}</h2>
      <p className="muted">{BACKGROUND_LABELS[character.background] || character.background || ""}</p>
      <div className="stat-grid">
        <Stat label="Cấp" value={character.level} />
        <Stat label="Sinh lực" value={`${character.hp}/${character.max_hp}`} />
        <Stat label="Thể lực" value={`${character.stamina}/${character.max_stamina}`} />
        <Stat label="Tinh thần" value={`${character.morale}/${character.max_morale}`} />
        <Stat label="Kinh nghiệm" value={character.experience} />
        <Stat label="Danh vọng" value={character.reputation} />
        <Stat label="Vàng" value={character.gold} />
      </div>
      <h3>Thuộc tính</h3>
      <div className="attr-grid">
        {Object.entries(attrs).map(([k, v]) => (
          <div key={k} className="attr">
            <span>{ATTR_LABELS[k] || k}</span>
            <strong>{v as number}</strong>
          </div>
        ))}
      </div>
      <h3>Kỹ năng</h3>
      <ul className="list">
        {(character.skills || []).map((s: any) => (
          <li key={s.skill_name}>
            {s.skill_name} <span className="muted">({s.level})</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: any }) {
  return (
    <div className="stat">
      <span className="muted">{label}</span>
      <strong>{value}</strong>
    </div>
  );
}