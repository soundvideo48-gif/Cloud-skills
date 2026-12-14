"""Search Wikimedia Commons for paintings and download up to N candidates per key (PD / CC0 / CC BY only).
   python -I pd_search.py <out dir> <json {key: [query, ...]}> [N]"""
import json, os, re, sys, time, urllib.parse, urllib.request
out, Q = sys.argv[1], json.loads(open(sys.argv[2], encoding="utf-8").read())
N = int(sys.argv[3]) if len(sys.argv) > 3 else 6
UA = {"User-Agent": "reel-short-broll/1.0 (personal video editing)"}
def get(url):
    for a in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(15 * (a + 1))
    raise RuntimeError("429 " + url)
api = lambda **k: json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(dict(format="json", **k))))
for key, queries in Q.items():
    d = os.path.join(out, key)
    if os.path.exists(os.path.join(d, "credits.txt")): continue
    os.makedirs(d, exist_ok=True)
    cred, seen, n = [], set(), 0
    for q in queries:
        for a in range(6):
            r = api(action="query", list="search", srsearch=q + " filetype:bitmap", srnamespace=6, srlimit=12)
            if "query" in r: break
            time.sleep(20 * (a + 1))
        else:
            continue
        for hit in r["query"]["search"]:
            t = hit["title"]
            if n >= N or t in seen or not re.search(r"\.(jpe?g|png)$", t, re.I): continue
            seen.add(t)
            p = next(iter(api(action="query", titles=t, prop="imageinfo", iiprop="url|extmetadata|size", iiurlwidth=1280)["query"]["pages"].values()))
            ii = p.get("imageinfo", [{}])[0]; md = ii.get("extmetadata", {})
            lic = md.get("LicenseShortName", {}).get("value", "?")
            if not re.search(r"public domain|pd|cc0|cc by(?!-nc|-nd)", lic, re.I) or ii.get("width", 0) < 700: continue
            art = re.sub("<[^>]+>", "", md.get("Artist", {}).get("value", "?")).strip()[:80]
            try:
                data = get(ii["thumburl"])
            except Exception as e:
                print("fail", t, e); time.sleep(3); continue
            fn = f"{key}_{n}.jpg"; open(os.path.join(d, fn), "wb").write(data)
            cred.append(f"{fn} | {t[5:]} | {art} | {lic} | {ii['descriptionurl']}"); n += 1; time.sleep(3)
    open(os.path.join(d, "credits.txt"), "w", encoding="utf-8").write("\n".join(cred) + "\n")
    print(key, n)
