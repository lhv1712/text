const BASE = import.meta.env.DEV ? "/api" : "";

export async function apiFetch<T = any>(
  path: string,
  opts: RequestInit = {},
): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  const text = await res.text();
  return (text ? JSON.parse(text) : null) as T;
}

export async function streamChat(
  message: string,
  onChunk: (text: string) => void,
  onDone: () => void,
): Promise<void> {
  const res = await fetch(BASE + "/ai/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt: message, max_tokens: 256 }),
  });
  if (!res.ok || !res.body) {
    onChunk("[lỗi: không thể kết nối AI]");
    onDone();
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";
    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed.startsWith("data:")) continue;
      const payload = trimmed.slice(5).trim();
      if (payload === "[DONE]") {
        onDone();
        return;
      }
      try {
        const obj = JSON.parse(payload);
        const text = obj.content || obj.choices?.[0]?.text || "";
        if (text) onChunk(text);
      } catch {
        if (payload) onChunk(payload);
      }
    }
  }
  onDone();
}