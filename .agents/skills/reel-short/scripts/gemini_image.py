"""Generate still images with Google's Gemini image model.

    python -I gemini_image.py --prompt "..." --out file.png [--aspect 3:4] [--model gemini-2.5-flash-image]
    python -I gemini_image.py --batch prompts.json --outdir <dir> [--aspect 3:4]     # {"name": "prompt", ...}
    python -I gemini_image.py --list-models

Fits broll_names.py --gen-cmd (called with --prompt and --out). The key is read from GEMINI_API_KEY
(or, on Windows, the user environment in the registry, so a fresh `setx` works without restarting the app).
Every prompt gets a modesty suffix: clothed figures, no nudity, no text.
"""
import argparse, json, os, sys, time

MODEST = (" All figures fully clothed in modest, period-appropriate robes; no nudity, no bare torsos, no statues of nudes;"
          " no text, no letters, no watermark, no frame.")
MODELS = ["gemini-2.5-flash-image", "gemini-2.5-flash-image-preview"]


def api_key():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not k and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as h:
                k = winreg.QueryValueEx(h, "GEMINI_API_KEY")[0]
        except OSError:
            k = None
    if not k:
        sys.exit("NO_KEY: set GEMINI_API_KEY (setx GEMINI_API_KEY \"...\") and retry")
    return k


def generate(client, prompt, out, aspect, model):
    from google.genai import types
    cfg = dict(response_modalities=["IMAGE"])
    try:
        cfg["image_config"] = types.ImageConfig(aspect_ratio=aspect)
    except Exception:
        prompt += f" Composition aspect ratio {aspect}."
    last = None
    for m in ([model] if model else MODELS):
        for attempt in range(3):
            try:
                r = client.models.generate_content(model=m, contents=[prompt + MODEST],
                                                   config=types.GenerateContentConfig(**cfg))
                for cand in r.candidates or []:
                    for part in (cand.content.parts if cand.content else []) or []:
                        if getattr(part, "inline_data", None) and part.inline_data.data:
                            os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
                            open(out, "wb").write(part.inline_data.data)
                            return m
                last = f"no image in response ({getattr(r, 'prompt_feedback', '')})"
                break
            except Exception as e:  # rate limit / transient -> back off; unknown model -> next model
                last = str(e)
                if "429" in last or "503" in last or "RESOURCE_EXHAUSTED" in last:
                    time.sleep(8 * (attempt + 1))
                    continue
                break
    raise RuntimeError(last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt"); ap.add_argument("--out")
    ap.add_argument("--batch"); ap.add_argument("--outdir")
    ap.add_argument("--aspect", default="3:4"); ap.add_argument("--model")
    ap.add_argument("--list-models", action="store_true")
    a = ap.parse_args()
    from google import genai
    client = genai.Client(api_key=api_key())
    if a.list_models:
        for m in client.models.list():
            if "image" in m.name or "imagen" in m.name:
                print(m.name)
        return
    jobs = [(p, os.path.join(a.outdir, n + ".png")) for n, p in json.load(open(a.batch, encoding="utf-8")).items()] \
        if a.batch else [(a.prompt, a.out)]
    bad = 0
    for p, out in jobs:
        if a.batch and os.path.exists(out):
            print("skip (exists)", out); continue
        try:
            print("ok", generate(client, p, out, a.aspect, a.model), out)
        except Exception as e:
            bad += 1
            print("FAILED", out, "->", str(e)[:300])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
