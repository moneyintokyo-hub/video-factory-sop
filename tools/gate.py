#!/usr/bin/env python3
"""發布關卡：一支影片上傳前，所有能用程式檢查的規矩都在這裡跑一遍。

用法：python3 tools/gate.py <成品資料夾> [--config gate.config.json]

每一關印出「查了什麼、查了幾個」。全部通過才寫出 gate_report.json，
裡面有成片的 sha256；上傳腳本用 tools/require.py 核對這份報告。
只用 Python 標準庫，影片檢查需要 ffprobe／ffmpeg。
"""
import hashlib, json, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = []


def chk(gid, rule, ok, msg, skip=False):
    RESULTS.append({"gate": gid, "rule": rule, "ok": bool(ok) or skip, "skip": skip, "msg": msg})
    print(f"{'SKIP' if skip else 'OK  ' if ok else 'FAIL'} {gid} [{rule}] {msg}")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def probe(mp4):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(mp4)],
                       capture_output=True, text=True).stdout
    j = json.loads(o)
    s = j["streams"][0]
    return s["width"], s["height"], float(j["format"]["duration"])


def loudness(mp4):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s*(-?\d+\.\d+) LUFS", e)
    return float(m[-1]) if m else None


def load_bans(path):
    """禁用語句表是 Markdown 表格：| `正規式` | 擋什麼 | 出處 |"""
    bans = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*`(.+?)`\s*\|\s*(.*?)\s*\|", line)
        if m:
            bans.append((re.compile(m.group(1).replace(r"\|", "|")), m.group(2)))
    return bans


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    out = Path(args[0]).resolve()
    cfg_path = Path(args[args.index("--config") + 1]) if "--config" in args else ROOT / "templates" / "gate.config.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    kind = "short" if (out / "SHORT").exists() else "long"
    spec = cfg[kind]

    # G01 成片剛好一支（舊版留在資料夾裡，上傳腳本可能挑錯）
    mp4s = sorted(out.glob("*.mp4"))
    chk("G01", "U1", len(mp4s) == 1, f"成片數量 {len(mp4s)}（要剛好一支）")
    mp4 = mp4s[0] if len(mp4s) == 1 else None

    # G02–G04 標題與說明
    mf = out / "youtube_meta.txt"
    chk("G02", "U2", mf.exists(), "youtube_meta.txt 存在")
    meta = mf.read_text(encoding="utf-8") if mf.exists() else ""
    lines = [l for l in meta.splitlines()]
    title = lines[0].strip() if lines else ""
    chk("G03", "T1", 0 < len(title) <= cfg["title_max"], f"標題 {len(title)} 字（上限 {cfg['title_max']}）")
    desc_top = "\n".join(lines[1:4])
    chk("G04", "L1", any(k in desc_top for k in cfg["desc_top_must_contain"]),
        f"說明前三行要有導流連結（{'／'.join(cfg['desc_top_must_contain'])}）")

    # G05 禁用語句：標題、說明、逐句稿全部掃
    bans = load_bans(ROOT / cfg["ban_table"])
    lj = out / "lines.json"
    script = json.loads(lj.read_text(encoding="utf-8")) if lj.exists() else []
    chk("G05", "S1", bool(script), f"lines.json 有 {len(script)} 句")
    texts = [("標題／說明", meta)] + [(f"第 {i+1} 句", s.get("text", "")) for i, s in enumerate(script)]
    hits = [f"{where}：{why}（{m.group(0)}）" for where, t in texts for rx, why in bans for m in [rx.search(t)] if m]
    chk("G06", "S2", not hits, f"禁用語句：掃了 {len(texts)} 段 × {len(bans)} 條，命中 {len(hits)}" + ("｜" + "；".join(hits[:3]) if hits else ""))

    # G07 一句不超過上限字數（太長的句子字幕會擠、配音會喘）
    longs = [i + 1 for i, s in enumerate(script) if len(s.get("text", "")) > cfg["line_max_chars"]]
    chk("G07", "S3", not longs, f"句長：查了 {len(script)} 句，超過 {cfg['line_max_chars']} 字的 {len(longs)} 句 {longs[:5]}")

    # G08 片尾固定句
    last = script[-1].get("text", "") if script else ""
    chk("G08", "S4", cfg["outro_signature"] in last, f"最後一句要有簽名句「{cfg['outro_signature']}」")

    # G09 鉤子表：0–30 秒、30–60 秒各寫了什麼把人留下
    ht = (out / "鉤子表.md").read_text(encoding="utf-8") if (out / "鉤子表.md").exists() else ""
    chk("G09", "S5", bool(re.search(r"0\s*[–-]\s*30", ht)) and bool(re.search(r"30\s*[–-]\s*60", ht)), "鉤子表.md 有 0–30、30–60 兩段")

    # G10 每個數字都有出處
    src = (out / "sources.md").read_text(encoding="utf-8") if (out / "sources.md").exists() else ""
    n_src = len(re.findall(r"https?://", src))
    chk("G10", "F1", n_src >= 1, f"sources.md 有 {n_src} 個出處連結")

    # G11 配音逐段用語音辨識回聽核對過
    wc = out / "build" / "whisper_check.json"
    W = json.loads(wc.read_text(encoding="utf-8")) if wc.exists() else []
    bad = [w["id"] for w in W if not w.get("ok")]
    if not wc.exists() and cfg.get("voice_check", "required") == "optional":
        chk("G11", "V1", False, "語音核對：沒有 build/whisper_check.json，這一關沒查（設定檔 voice_check 改 required 就會擋）", skip=True)
    else:
        chk("G11", "V1", bool(W) and not bad and len(W) >= len(script),
            f"語音核對：{len(W)}／{len(script)} 句，沒過 {len(bad)} 句 {bad[:5]}")

    # G12–G14 成片規格
    if mp4:
        w, h, d = probe(mp4)
        chk("G12", "C1", [w, h] == spec["size"], f"畫面 {w}x{h}（要 {spec['size'][0]}x{spec['size'][1]}）")
        chk("G13", "C1", spec["min_sec"] <= d <= spec["max_sec"], f"片長 {d:.1f} 秒（{spec['min_sec']}–{spec['max_sec']}）")
        lu = loudness(mp4)
        lo, hi = cfg["lufs"]
        chk("G14", "C2", lu is not None and lo <= lu <= hi, f"響度 {lu} LUFS（要 {lo}～{hi}）")

    # G15 頻道主點頭的紀錄，而且點頭的是「這一支」
    ap = (out / "approval.md").read_text(encoding="utf-8") if (out / "approval.md").exists() else ""
    digest = sha256(mp4) if mp4 else ""
    chk("G15", "X1", bool(digest) and digest in ap, "approval.md 的 sha256 等於現在這支成片（改過片就要重新給人看）")

    ok = all(r["ok"] for r in RESULTS)
    n_skip = sum(r["skip"] for r in RESULTS)
    print(f"\n{'通過' if ok else '沒過'}：{sum(r['ok'] and not r['skip'] for r in RESULTS)}／{len(RESULTS)} 關"
          + (f"（另有 {n_skip} 關沒查）" if n_skip else ""))
    rp = out / "gate_report.json"
    if ok:
        rp.write_text(json.dumps({"pass": True, "sha256": digest, "kind": kind, "time": int(time.time()),
                                  "results": RESULTS}, ensure_ascii=False, indent=1), encoding="utf-8")
    elif rp.exists():
        rp.unlink()  # 沒過就不能留著舊的通過報告
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
