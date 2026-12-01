import { useGame } from "../context/GameContext";

export function SettingsModal({ onClose }: { onClose: () => void }) {
  const { settings, setSettings } = useGame();
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Cài đặt</h2>
        <label>
          Giao diện
          <select
            value={settings.theme}
            onChange={(e) => setSettings({ ...settings, theme: e.target.value as any })}
          >
            <option value="dark">Tối</option>
            <option value="light">Sáng</option>
          </select>
        </label>
        <label>
          Cỡ chữ
          <input
            type="number"
            min={12}
            max={24}
            value={settings.textSize}
            onChange={(e) => setSettings({ ...settings, textSize: Number(e.target.value) })}
          />
        </label>
        <label>
          Số token AI tối đa
          <input
            type="number"
            min={64}
            max={1024}
            value={settings.aiMaxTokens}
            onChange={(e) => setSettings({ ...settings, aiMaxTokens: Number(e.target.value) })}
          />
        </label>
        <button onClick={onClose}>Đóng</button>
      </div>
    </div>
  );
}