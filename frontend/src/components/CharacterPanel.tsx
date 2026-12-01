import { useGame } from "../context/GameContext";

export function CharacterPanel() {
  const { character } = useGame();
  if (!character) return <div className="panel">Chua co nhan vat.</div>;

  const attrs = character.attributes || {};
  return (
    <div className="panel">
      <h2>{character.name}</h2>
      <p className="muted">{character.background || ""}</p>
      <div className="stat-grid">
        <Stat label="Cap" value={character.level} />
        <Stat label="HP" value={`${character.hp}/${character.max_hp}`} />
        <Stat label="The luc" value={`${character.stamina}/${character.max_stamina}`} />
        <Stat label="Tam trang" value={`${character.morale}/${character.max_morale}`} />
        <Stat label="Kinh nghiem" value={character.experience} />
        <Stat label="Danh vong" value={character.reputation} />
        <Stat label="Vang" value={character.gold} />
      </div>
      <h3>Thuoc tinh</h3>
      <div className="attr-grid">
        {Object.entries(attrs).map(([k, v]) => (
          <div key={k} className="attr">
            <span>{k}</span>
            <strong>{v as number}</strong>
          </div>
        ))}
      </div>
      <h3>Ky nang</h3>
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