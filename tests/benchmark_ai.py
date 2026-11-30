import json
import subprocess
import time
from pathlib import Path

import httpx

SERVER = Path("models/llama-bin/llama-server.exe")
MODEL = Path("models/qwen2.5-3b-instruct.Q4_K_M.gguf")
PORT = 8080
BASE_URL = f"http://127.0.0.1:{PORT}"

CONFIGS = [
    {"name": "baseline",        "ngl": 99, "ctx": 4096, "threads": 4},
    {"name": "reduced_ctx",     "ngl": 99, "ctx": 2048, "threads": 8},
    {"name": "partial_offload", "ngl": 40, "ctx": 2048, "threads": 8},
    {"name": "cpu_only",        "ngl": 0,  "ctx": 2048, "threads": 8},
    {"name": "cpu_max",         "ngl": 0,  "ctx": 2048, "threads": 12},
]

PROMPT = "Write a 100-word story about ancient China."
MAX_TOKENS = 128


def kill_server():
    subprocess.run(
        ["taskkill", "/F", "/IM", "llama-server.exe"],
        capture_output=True,
    )
    time.sleep(2)


def start_server(cfg):
    cmd = [
        str(SERVER),
        "-m", str(MODEL),
        "--port", str(PORT),
        "-c", str(cfg["ctx"]),
        "-ngl", str(cfg["ngl"]),
        "-t", str(cfg["threads"]),
        "--host", "127.0.0.1",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + 90
    while time.time() < deadline:
        try:
            r = httpx.get(f"{BASE_URL}/health", timeout=2)
            if r.status_code == 200:
                return proc
        except Exception:
            pass
        time.sleep(1)
    proc.terminate()
    raise RuntimeError(f"Server failed to start for {cfg['name']}")


def measure(cfg):
    kill_server()
    proc = start_server(cfg)
    try:
        payload = {"prompt": PROMPT, "n_predict": MAX_TOKENS, "stream": False}
        start = time.perf_counter()
        r = httpx.post(f"{BASE_URL}/completion", json=payload, timeout=120)
        elapsed = time.perf_counter() - start
        r.raise_for_status()
        data = r.json()
        text = data.get("content") or data.get("choices", [{}])[0].get("text", "")
        tokens = max(1, len(text) // 4)
        tps = round(tokens / elapsed, 1)
        return {"name": cfg["name"], "tokens": tokens, "duration_s": round(elapsed, 1), "tps": tps}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        time.sleep(1)


def main():
    if not SERVER.exists() or not MODEL.exists():
        print("ERROR: llama-server.exe or model file missing")
        return

    results = []
    for cfg in CONFIGS:
        print(f"Testing {cfg['name']} (ngl={cfg['ngl']}, ctx={cfg['ctx']}, t={cfg['threads']})...")
        try:
            res = measure(cfg)
            results.append(res)
            print(f"  -> {res['tps']} tok/s ({res['tokens']} tokens in {res['duration_s']}s)")
        except Exception as e:
            print(f"  -> FAILED: {e}")
            results.append({"name": cfg["name"], "tps": 0, "error": str(e)})

    kill_server()

    print("\n" + "=" * 60)
    print("BENCHMARK RESULTS (sorted by tok/s)")
    print("=" * 60)
    for r in sorted(results, key=lambda x: x["tps"], reverse=True):
        if "error" in r:
            print(f"  {r['name']:20s} FAILED: {r['error']}")
        else:
            print(f"  {r['name']:20s} {r['tps']:6.1f} tok/s  ({r['tokens']} tok, {r['duration_s']}s)")
    print("=" * 60)

    winner = max(results, key=lambda x: x["tps"])
    print(f"\nWinner: {winner['name']} with {winner['tps']} tok/s")


if __name__ == "__main__":
    main()