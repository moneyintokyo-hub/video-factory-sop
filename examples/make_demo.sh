#!/bin/bash
# 把示範專案的逐句稿做成一支真的短片，再跑完整關卡。需要 Python 3 和 ffmpeg。
set -e
cd "$(dirname "$0")/.."
D=examples/demo_short
rm -f $D/*.mp4 $D/approval.md $D/gate_report.json
echo "== 一、逐句稿 → 配音 → 字卡 → 成片 =="
python3 tools/make_video.py $D
echo
echo "== 二、第一次過關卡：還沒有人點頭，G15 會擋 =="
python3 tools/gate.py $D || true
echo
echo "== 三、看過片、點頭之後再過一次 =="
python3 tools/approve.py $D "ok，可以發"
python3 tools/gate.py $D
python3 tools/require.py $D
