#!/usr/bin/env python3
"""記下頻道主點頭的原話和這支成片的 sha256。

用法：python3 tools/approve.py <專案資料夾> "頻道主的原話"

只有頻道主本人看過成片、說可以之後才跑這一支。片子改過，sha256 就對不上，要重新給人看。
"""
import hashlib, sys, time
from pathlib import Path

if len(sys.argv) < 3:
    sys.exit(__doc__)
out = Path(sys.argv[1]).resolve()
mp4s = sorted(out.glob("*.mp4"))
if len(mp4s) != 1:
    sys.exit(f"成片要剛好一支，現在有 {len(mp4s)} 支")
digest = hashlib.sha256(mp4s[0].read_bytes()).hexdigest()
(out / "approval.md").write_text(
    f"# 頻道主點頭紀錄\n\n- 時間：{time.strftime('%Y-%m-%d %H:%M')}\n- 原話：「{sys.argv[2]}」\n"
    f"- 成片：{mp4s[0].name}\n- 成片 sha256：{digest}\n", encoding="utf-8")
print(f"已記錄：{out / 'approval.md'}")
