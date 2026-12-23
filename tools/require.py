#!/usr/bin/env python3
"""上傳腳本開工前呼叫：沒有關卡報告、沒通過、或成片在過關之後被改過，一律拒絕。

在你的上傳腳本最前面：
    from require import require
    mp4 = require("成品/EP01_範例")   # 回傳核對過的成片路徑；不合格直接結束程式
"""
import hashlib, json, sys
from pathlib import Path


def require(folder):
    out = Path(folder)
    rp = out / "gate_report.json"
    if not rp.exists():
        sys.exit(f"拒絕上傳：{out} 沒有 gate_report.json，先跑 tools/gate.py")
    rep = json.loads(rp.read_text(encoding="utf-8"))
    mp4s = sorted(out.glob("*.mp4"))
    if not rep.get("pass") or len(mp4s) != 1:
        sys.exit("拒絕上傳：關卡沒過，或成片不是剛好一支")
    h = hashlib.sha256(mp4s[0].read_bytes()).hexdigest()
    if h != rep.get("sha256"):
        sys.exit("拒絕上傳：成片在過關之後被改過，重跑 tools/gate.py")
    return mp4s[0]


if __name__ == "__main__":
    print("可以上傳：", require(sys.argv[1]))
