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
  try {
    const res = await fetch(BASE + "/ai/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: message, max_tokens: 256 }),
    });
    if (!res.ok) {
      onChunk("[lỗi: không thể kết nối AI]");
      onDone();
      return;
    }
    const data = await res.json();
    if (data.text) onChunk(data.text);
    onDone();
  } catch {
    onChunk("[lỗi: không thể kết nối AI]");
    onDone();
  }
}