#!/usr/bin/env python3
"""把逐句稿做成一支有配音、有字卡的影片。

用法：python3 tools/make_video.py <專案資料夾> [--config gate.config.json] [--voice auto|say|espeak|none]

讀 <專案資料夾>/lines.json，一句一個畫面：
  {"id": "s01", "text": "畫面上的字", "say": "要唸的字（可省略）", "image": "背景圖（可省略）"}
資料夾裡有 SHORT 檔就做直式 1080x1920，沒有就做橫式 1920x1080。
輸出 <專案資料夾>/video.mp4，響度已校正到 -16 LUFS。

只用 Python 標準庫，需要 ffmpeg。配音預設用系統內建的語音：
  macOS 用 say、Linux 用 espeak-ng；都沒有就做無聲版。
要換成自己的聲音，在設定檔的 video.tts_cmd 填一行指令，例如
  "mytts --text {text} --out {out}"   （{out} 要是 wav 檔）
"""
import json, platform, re, shlex, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "C:/Windows/Fonts/msjhbd.ttc",
    "C:/Windows/Fonts/msjh.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]
DEFAULT = {"brand": "", "bg": "#0d0f14", "fg": "#ffffff", "accent": "#e8b84a",
           "font": "", "voice": "", "tts_cmd": "", "gap_sec": 0.3}


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.exit(f"指令失敗：{' '.join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}")
    return r


def duration(p):
    o = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]).stdout
    return float(o.strip())


def pick_font(cfg):
    for f in ([cfg["font"]] if cfg["font"] else []) + FONTS:
        if Path(f).exists():
            return f
    sys.exit("找不到中文字型。請在設定檔的 video.font 填一個字型檔的完整路徑。")


def esc(path):
    """ffmpeg 濾鏡參數裡的路徑：反斜線換正斜線，冒號要跳脫。"""
    return "'" + str(path).replace("\\", "/").replace(":", "\\:") + "'"


def color(c):
    return "0x" + c.lstrip("#")


def wrap(text, n):
    """每行最多 n 個字；各行長度盡量平均，標點不放行首。"""
    k = -(-len(text) // n)
    t = -(-len(text) // k)
    punct = "，。？！；：、"
    rows, cur = [], ""
    for i, ch in enumerate(text):
        cur += ch
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if nxt and nxt not in punct and (len(cur) >= t or (ch in punct and len(cur) >= t * 0.6)):
            rows.append(cur)
            cur = ""
    if cur:
        rows.append(cur)
    return [r.strip() for r in rows if r.strip()]


def pick_voice(mode):
    if mode != "auto":
        return mode
    if shutil.which("say"):
        return "say"
    if shutil.which("espeak-ng"):
        return "espeak"
    return "none"


def say_voice(cfg):
    if cfg["voice"]:
        return cfg["voice"]
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    names = [re.split(r"\s{2,}", l)[0] for l in out.splitlines() if "zh_TW" in l]
    for want in ("Meijia", "美佳"):
        for n in names:
            if want in n:
                return n
    return names[0] if names else ""


def tts(text, wav, mode, cfg, build):
    if cfg["tts_cmd"]:
        cmd = [a.replace("{text}", text).replace("{out}", str(wav)) for a in shlex.split(cfg["tts_cmd"])]
        run(cmd)
        raw = wav
    elif mode == "say":
        raw = build / (wav.stem + ".aiff")
        v = say_voice(cfg)
        run(["say"] + (["-v", v] if v else []) + ["-o", str(raw), text])
    elif mode == "espeak":
        raw = build / (wav.stem + "_raw.wav")
        run(["espeak-ng", "-v", "cmn", "-s", "165", "-w", str(raw), text])
    else:
        sec = max(1.5, len(text) * 0.25)
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
             "-t", f"{sec:.2f}", str(wav)])
        return
    tmp = build / (wav.stem + "_48k.wav")
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-ar", "48000", "-ac", "1",
         "-af", f"apad=pad_dur={cfg['gap_sec']}", str(tmp)])
    tmp.replace(wav)


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-"):
        sys.exit(__doc__)
    proj = Path(args[0]).resolve()
    cfg_path = Path(args[args.index("--config") + 1]) if "--config" in args else ROOT / "templates" / "gate.config.json"
    full = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg = {**DEFAULT, **full.get("video", {})}
    mode = pick_voice(args[args.index("--voice") + 1] if "--voice" in args else "auto")
    short = (proj / "SHORT").exists()
    W, H = full["short" if short else "long"]["size"]
    lines = json.loads((proj / "lines.json").read_text(encoding="utf-8"))
    if not lines:
        sys.exit("lines.json 是空的")
    build = proj / "build"
    build.mkdir(exist_ok=True)
    font = esc(pick_font(cfg))
    big = 92 if short else 84
    per_row = int((W * 0.84) // big)
    print(f"{'直式' if short else '橫式'} {W}x{H}｜{len(lines)} 句｜配音：{cfg['tts_cmd'] and '自訂指令' or mode}")

    segs = []
    for i, ln in enumerate(lines):
        sid = ln.get("id", f"s{i+1:02d}")
        wav = build / f"{sid}.wav"
        tts(ln.get("say") or ln["text"], wav, mode, cfg, build)
        dur = duration(wav)
        rows = wrap(ln["text"], per_row)
        img = proj / ln["image"] if ln.get("image") else None
        vf = []
        if img:
            vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"drawbox=0:0:{W}:{H}:color=black@0.45:t=fill")
        if cfg["brand"]:
            (build / "brand.txt").write_text(cfg["brand"], encoding="utf-8")
            vf.append(f"drawtext=fontfile={font}:textfile={esc(build / 'brand.txt')}:fontsize={big // 2.4:.0f}"
                      f":fontcolor={color(cfg['accent'])}:x={W * 0.06:.0f}:y={H * 0.05:.0f}")
        step = int(big * 1.45)
        y0 = (H - step * len(rows)) // 2
        for r, row in enumerate(rows):
            tf = build / f"{sid}_{r}.txt"
            tf.write_text(row, encoding="utf-8")
            vf.append(f"drawtext=fontfile={font}:textfile={esc(tf)}:fontsize={big}:fontcolor={color(cfg['fg'])}"
                      f":x=(w-text_w)/2:y={y0 + r * step}")
        bar_w = int(W * (i + 1) / len(lines))
        vf.append(f"drawbox=0:{H - 14}:{bar_w}:14:color={color(cfg['accent'])}:t=fill")
        vf.append("fade=t=in:st=0:d=0.15")
        seg = build / f"{sid}.mp4"
        src = ["-loop", "1", "-i", str(img)] if img else ["-f", "lavfi", "-i", f"color=c={color(cfg['bg'])}:s={W}x{H}:r=30"]
        run(["ffmpeg", "-loglevel", "error", "-y"] + src + ["-i", str(wav), "-vf", ",".join(vf), "-t", f"{dur:.3f}",
             "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(seg)])
        segs.append(seg)
        print(f"  {sid} {dur:5.1f} 秒  {ln['text']}")

    lst = build / "concat.txt"
    lst.write_text("".join(f"file '{s.name}'\n" for s in segs), encoding="utf-8")
    joined = build / "joined.mp4"
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", joined.name],
        cwd=build)

    out = proj / "video.mp4"
    if mode == "none" and not cfg["tts_cmd"]:
        shutil.copy(joined, out)
        print("沒有配音引擎，做的是無聲版；響度那一關不會過。")
    else:
        # 響度兩遍：先量，再照量到的數字線性校正到 -16 LUFS
        e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(joined), "-af",
                            "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
        m = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
        af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
              f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
        run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(joined), "-c:v", "copy", "-af", af,
             "-ar", "48000", "-c:a", "aac", "-b:a", "192k", str(out)])
    print(f"完成：{out}（{duration(out):.1f} 秒）")
    if platform.system() == "Darwin":
        print(f"預覽：open '{out}'")


if __name__ == "__main__":
    main()
