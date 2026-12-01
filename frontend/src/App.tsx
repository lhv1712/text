import { useState } from "react";
import { useGame } from "./context/GameContext";
import { TopBar } from "./components/TopBar";
import { CharacterPanel } from "./components/CharacterPanel";
import { MapPanel } from "./components/MapPanel";
import { QuestPanel } from "./components/QuestPanel";
import { FactionPanel } from "./components/FactionPanel";
import { EconomyPanel } from "./components/EconomyPanel";
import { MilitaryPanel } from "./components/MilitaryPanel";
import { ChatPanel } from "./components/ChatPanel";
import { TimelinePanel } from "./components/TimelinePanel";
import { SettingsModal } from "./components/SettingsModal";
import { PlayerPicker } from "./components/PlayerPicker";

type Tab = "quest" | "faction" | "economy" | "military";

export default function App() {
  const { playerId } = useGame();
  const [tab, setTab] = useState<Tab>("quest");
  const [settingsOpen, setSettingsOpen] = useState(false);

  if (playerId == null) return <PlayerPicker />;

  return (
    <div className="app">
      <TopBar onOpenSettings={() => setSettingsOpen(true)} />
      <div className="left">
        <CharacterPanel />
      </div>
      <div className="center">
        <MapPanel />
      </div>
      <div className="right">
        <div className="tabs">
          <button className={tab === "quest" ? "active" : ""} onClick={() => setTab("quest")}>
            Nhiệm vụ
          </button>
          <button className={tab === "faction" ? "active" : ""} onClick={() => setTab("faction")}>
            Thế lực
          </button>
          <button className={tab === "economy" ? "active" : ""} onClick={() => setTab("economy")}>
            Kinh tế
          </button>
          <button className={tab === "military" ? "active" : ""} onClick={() => setTab("military")}>
            Quân sự
          </button>
        </div>
        {tab === "quest" ? <QuestPanel /> : null}
        {tab === "faction" ? <FactionPanel /> : null}
        {tab === "economy" ? <EconomyPanel /> : null}
        {tab === "military" ? <MilitaryPanel /> : null}
      </div>
      <div className="bottom">
        <ChatPanel />
        <TimelinePanel />
      </div>
      {settingsOpen ? <SettingsModal onClose={() => setSettingsOpen(false)} /> : null}
    </div>
  );
}