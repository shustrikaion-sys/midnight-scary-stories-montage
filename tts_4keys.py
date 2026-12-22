#!/usr/bin/env python3
"""Midnight Scary Stories TTS: story split into N chunks, voiced in parallel,
each chunk on its OWN Gemini key. Keys 1-4 = GitHub secrets
GEMINI_API_KEY_1..4; locally the four vault connectors
custom.google-gemini / -2 / -3 / -4 (Gemini 4 is horror-voice only).
Uses whichever keys exist (min 1): a missing secret reduces parallelism,
it does not break the run. On 429/5xx a chunk rotates to the next key.
Voice: Puck, hushed horror storyteller, almost a whisper.
Usage: python3 tts_4keys.py story.txt voice.wav [--dry-run]
"""
import base64, json, os, sys, threading, urllib.error, urllib.request, wave

ENV_KEYS = [os.environ.get(f"GEMINI_API_KEY_{i}", "") for i in (1, 2, 3, 4)]
CONNS = ["custom.google-gemini", "custom.google-gemini-2",
         "custom.google-gemini-3", "custom.google-gemini-4"]
# In Actions (CI=true) only secrets count; locally all 4 connectors exist.
if os.environ.get("CI"):
    AVAILABLE = [i for i in (3,0,1,2) if ENV_KEYS[i]]  # key4 horror lane first, 1-3 borrowed idle lanes
else:
    AVAILABLE = [3, 0, 1, 2]  # key4 horror lane first
URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
       "gemini-3.1-flash-tts-preview:generateContent")
STYLE = ("# AUDIO PROFILE: Midnight horror storyteller\n## DIRECTOR'S NOTES\n"
  "Style: a man telling a scary true story at night, hushed and intimate, "
  "almost a whisper but clear. Slow pace, long dramatic pauses before "
  "frightening details, voice drops lower at scary moments, breath audible, "
  "tension building. Never cheerful, never announcer-like. English, "
  "neutral American accent.\n## TRANSCRIPT\n")

def split_n(text, n):
    paras = [p.strip() for p in text.split("\n\n") if p.strip()]
    total = sum(len(p) for p in paras)
    chunks, cur, acc = [], [], 0
    for p in paras:
        cur.append(p); acc += len(p)
        if acc >= total / n and len(chunks) < n - 1:
            chunks.append("\n\n".join(cur)); cur, acc = [], 0
    if cur:
        chunks.append("\n\n".join(cur))
    return chunks

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        raise RuntimeError("redirect refused")

def tts_chunk(idx, text, out_pcm, errors):
    body = json.dumps({"contents": [{"parts": [{"text": STYLE + text}]}],
        "generationConfig": {"responseModalities": ["AUDIO"],
        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig":
        {"voiceName": "Puck"}}}}}).encode()
    order = AVAILABLE[idx % len(AVAILABLE):] + AVAILABLE[:idx % len(AVAILABLE)]
    for k in order:
        req = urllib.request.Request(URL, data=body,
            headers={"Content-Type": "application/json"}, method="POST")
        if ENV_KEYS[k]:
            req.add_header("x-goog-api-key", ENV_KEYS[k])
        else:
            sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
            from dynamic_credentials import add_surrogate_to_request
            add_surrogate_to_request(req, CONNS[k],
                allowed_hosts=["generativelanguage.googleapis.com"])
        try:
            with urllib.request.build_opener(NoRedirect()).open(
                    req, timeout=300) as r:
                data = json.loads(r.read().decode())
            for part in data["candidates"][0]["content"]["parts"]:
                if "inlineData" in part:
                    out_pcm[idx] = base64.b64decode(part["inlineData"]["data"])
                    print(f"chunk{idx+1} OK via key{k+1} ({len(text)} chars)",
                          flush=True)
                    return
            errors[idx] = "empty audio"
        except urllib.error.HTTPError as e:
            errors[idx] = (f"{e.code} via key{k+1}: "
                           f"{e.read().decode('utf-8', 'replace')[:200]}")
            print(f"chunk{idx+1} {errors[idx]}", flush=True)
            if e.code not in (429, 500, 502, 503):
                return
        except Exception as e:
            errors[idx] = str(e)
            print(f"chunk{idx+1} err {e}", flush=True)

def main():
    if not AVAILABLE:
        raise SystemExit("No GEMINI_API_KEY_1..4 secrets set in this repo. "
                         "Settings -> Secrets and variables -> Actions.")
    story, out = sys.argv[1], sys.argv[2]
    chunks = split_n(open(story).read(), len(AVAILABLE))
    for i, c in enumerate(chunks):
        print(f"chunk{i+1}: {len(c)} chars -> primary key{AVAILABLE[i]+1}")
    if "--dry-run" in sys.argv:
        return
    pcm, errors = [None] * len(chunks), [None] * len(chunks)
    threads = [threading.Thread(target=tts_chunk,
               args=(i, chunks[i], pcm, errors)) for i in range(len(chunks))]
    [t.start() for t in threads]
    [t.join() for t in threads]
    if any(p is None for p in pcm):
        raise SystemExit(f"TTS failed: {errors}")
    silence = b"\x00\x00" * int(24000 * 0.6)
    with wave.open(out, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(silence.join(pcm))
    secs = sum(len(p) for p in pcm) / 48000
    print(f"OK {out} ~{secs:.0f}s voice, {len(chunks)} keys in parallel")

if __name__ == "__main__":
    main()
