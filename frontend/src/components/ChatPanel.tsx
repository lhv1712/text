import { useRef, useState } from "react";
import { streamChat } from "../api/client";

type Msg = { role: "user" | "ai"; text: string };

export function ChatPanel() {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  const send = async () => {
    const text = input.trim();
    if (!text || busy) return;
    setInput("");
    setMessages((m) => [...m, { role: "user", text }]);
    setMessages((m) => [...m, { role: "ai", text: "" }]);
    setBusy(true);
    await streamChat(
      text,
      (chunk) =>
        setMessages((m) => {
          const copy = [...m];
          copy[copy.length - 1] = { role: "ai", text: copy[copy.length - 1].text + chunk };
          return copy;
        }),
      () => {
        setMessages((m) => {
          const copy = [...m];
          const last = copy[copy.length - 1];
          if (last) {
            copy[copy.length - 1] = {
              ...last,
              text: last.text.replace(/[ \t]{3,}/g, " ").trim(),
            };
          }
          return copy;
        });
        setBusy(false);
      },
    );
    scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight);
  };

  return (
    <div className="panel chat-panel">
      <h2>Quản Trò Chơi AI</h2>
      <div className="chat-log" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={"msg " + m.role}>
            {m.text}
          </div>
        ))}
      </div>
      <div className="row">
        <input
          value={input}
          placeholder="Nhập lệnh..."
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button onClick={send} disabled={busy}>
          Gửi
        </button>
      </div>
    </div>
  );
}