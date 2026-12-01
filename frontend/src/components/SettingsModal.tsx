import { useGame } from "../context/GameContext";

export function SettingsModal({ onClose }: { onClose: () => void }) {
  const { settings, setSettings } = useGame();
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>Cai dat</h2>
        <label>
          Theme
          <select
            value={settings.theme}
            onChange={(e) => setSettings({ ...settings, theme: e.target.value as any })}
          >
            <option value="dark">Toi</option>
            <option value="light">Sang</option>
          </select>
        </label>
        <label>
          Co chu
          <input
            type="number"
            min={12}
            max={24}
            value={settings.textSize}
            onChange={(e) => setSettings({ ...settings, textSize: Number(e.target.value) })}
          />
        </label>
        <label>
          AI max tokens
          <input
            type="number"
            min={64}
            max={1024}
            value={settings.aiMaxTokens}
            onChange={(e) => setSettings({ ...settings, aiMaxTokens: Number(e.target.value) })}
          />
        </label>
        <button onClick={onClose}>Dong</button>
      </div>
    </div>
  );
}