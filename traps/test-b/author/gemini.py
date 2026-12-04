"""python3 gemini.py OUT.json PROMPT_FILE [EXTRA_FILE...] — one call to Gemini, JSON out, usage appended to usage.jsonl"""
import json, os, sys, time, urllib.request, pathlib

MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-neon")
out, *parts = sys.argv[1:]
text = "\n\n".join(pathlib.Path(p).read_text(encoding="utf-8") for p in parts)
body = {"contents": [{"role": "user", "parts": [{"text": text}]}],
        "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 65536, "temperature": 1.0}}
url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:streamGenerateContent?alt=sse"
for attempt in range(4):
    try:
        req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
        t0 = time.time()
        chunks = []
        with urllib.request.urlopen(req, timeout=600) as resp:
            for line in resp:
                line = line.decode().strip()
                if line.startswith("data:"):
                    chunks.append(json.loads(line[5:]))
        parts = [p for c in chunks for cand in c.get("candidates", []) for p in cand.get("content", {}).get("parts", [])]
        last = chunks[-1]
        d = {"candidates": [{"content": {"parts": parts}, "finishReason": next((cand.get("finishReason") for c in reversed(chunks) for cand in c.get("candidates", []) if cand.get("finishReason")), None)}],
             "usageMetadata": last.get("usageMetadata", {}), "modelVersion": last.get("modelVersion")}
        if not parts:
            raise RuntimeError("empty stream")
        break
    except Exception as e:
        print("retry", attempt, e, file=sys.stderr); time.sleep(20 * (attempt + 1))
else:
    sys.exit("failed")
cand = d["candidates"][0]
txt = "".join(p.get("text", "") for p in cand["content"]["parts"] if not p.get("thought"))
here = pathlib.Path(__file__).parent
with open(here / "usage.jsonl", "a") as f:
    f.write(json.dumps({"out": out, "model": d.get("modelVersion"), "finish": cand.get("finishReason"), "sec": round(time.time() - t0), **d.get("usageMetadata", {})}) + "\n")
pathlib.Path(out).write_text(txt, encoding="utf-8")
try:
    print(out, "pairs:", len(json.loads(txt)["pairs"]), cand.get("finishReason"), d.get("usageMetadata", {}).get("candidatesTokenCount"))
except Exception as e:
    print(out, "NOT JSON", e, cand.get("finishReason"))
