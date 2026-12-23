# Video Factory SOP｜把影片製作規矩寫成程式

一個人加幾個 AI agent，每天穩定產出 YouTube 長片和 Shorts 的製作流程。裡面有十個板塊的做法、可以直接跑的出片工具和發布關卡，還有一份給 Claude 讀的工作說明：把倉庫交給 Claude，說一句主題，它就照這套流程做出一支片。

流程拆成十個板塊，每一塊只靠檔案跟前後銜接。你可以只換其中一塊（聲音、畫面、檢查規則），套到自己的頻道。

![一支影片從選題到公開](docs/pipeline.svg)

## 用 Claude 做第一支片

需要 Python 3、ffmpeg，和 [Claude Code](https://claude.com/claude-code)（或任何能讀寫檔案、跑指令的 Claude）。

```bash
git clone https://github.com/moneyintokyo-hub/video-factory-sop.git
```

```bash
cd video-factory-sop && claude
```

然後直接說：

> 幫我做一支 30 秒的直式短片，主題是「為什麼 RSI 到 70 不一定要賣」。

Claude 會讀 [`CLAUDE.md`](CLAUDE.md)，照順序做完這些事：

| 它做什麼 | 產出 |
|---|---|
| 查資料、記出處 | `sources.md` |
| 寫逐句稿和前 60 秒的鉤子 | `lines.json`、`鉤子表.md` |
| 寫標題和說明 | `youtube_meta.txt` |
| 配音、做字卡、合成 | `video.mp4` |
| 跑 15 道關卡，沒過自己改 | 關卡輸出 |
| 把成片給你看，等你說可以 | `approval.md`、`gate_report.json` |

不用 Claude 也能跑，見下面的[五分鐘試跑](#五分鐘試跑)。

---

## 這套流程跑出來的數字

| | |
|---|---|
| **288** 個流程版本 | 兩個多月內，每改一次規矩升一版 |
| **170** 條規矩 | 每一條都記著日期和當時的原話 |
| **85** 支自動檢查腳本 | 每一支對應一條被反覆提過的意見 |
| **70** 條禁用語句正規式 | 把「AI 味」的句子擋在配音之前 |
| **19** 道發布關卡 | 沒過就傳不上去 |
| **1,640** 次提交 | 流程本身也在版本控制裡 |
| **3** 台機器、多個 agent 同時做 | 靠一份倉庫同步規矩 |

這是流程在一個中文財經教學頻道跑到 2026 年 12 月的統計。倉庫裡附的是能直接執行的精簡版（15 道關卡），規矩和門檻都是實際在用的。

## 核心想法

多數團隊把製作規範寫成文件，然後靠人記得。我們的做法是：

> **頻道主每提一次意見，就變成一條規矩；同一個意見出現第二次，就變成一道會擋住上傳的程式檢查。**

所以品質不靠誰的記性，新加入的人或新開的 AI 對話，第一天就受同樣的檢查。

```mermaid
flowchart LR
  A[頻道主的一句意見] --> B[規矩表<br/>日期＋原話]
  B --> C{能用程式查嗎}
  C -->|能| D[發布關卡／禁用語句表]
  C -->|不能| E[人工清單]
  D --> F[流程版本 +1]
  E --> F
  F --> G[下一支片]
  G -->|數據＋新意見| A
```

## 系統架構

```mermaid
flowchart LR
  subgraph 倉庫["Git 倉庫（唯一的規矩來源）"]
    R1[規矩表]
    R2[禁用語句表]
    R3[關卡程式]
    R4[HANDOFF／工作日誌]
    R5[VERSION／CHANGELOG]
  end
  H((頻道主)) -->|方向、審片、點頭| AG
  subgraph AG["AI agents"]
    A1[選題＋腳本]
    A2[配音＋渲染]
    A3[上傳＋後台]
  end
  倉庫 <-->|開工先拉、改完就推| AG
  A2 --> V[本機聲音模型]
  A2 --> RD[無頭瀏覽器＋ffmpeg]
  A3 --> YT[影片平台 API]
  YT -->|數據| A1
```

## 十個板塊

每個板塊一份文件，格式相同：回答什麼問題 → 輸入輸出 → 做法 → 檢查 → **換成你的頻道怎麼改**。

| # | 板塊 | 產出 | 換頻道時要不要改 |
|---|---|---|---|
| 01 | [頻道定位](modules/01_頻道定位.md) | `channel.md` | **一定要** |
| 02 | [選題](modules/02_選題.md) | `source.json` | 改門檻 |
| 03 | [腳本](modules/03_腳本.md) | `lines.json`、`鉤子表.md` | 換禁用語句表 |
| 04 | [配音](modules/04_配音.md) | 音檔、`whisper_check.json` | 換聲音路線 |
| 05 | [畫面](modules/05_畫面.md) | 成片 mp4 | 換渲染方式 |
| 06 | [發布關卡](modules/06_發布關卡.md) | `gate_report.json` | 改設定檔 |
| 07 | [封面標題](modules/07_封面標題.md) | `cover.png`、`youtube_meta.txt` | 換封面公式 |
| 08 | [上傳發布](modules/08_上傳發布.md) | `uploads.json` | 改權限表 |
| 09 | [復盤](modules/09_復盤.md) | 台賬、週復盤 | 換指標 |
| 10 | [人機協作](modules/10_人機協作.md) | `HANDOFF.md`、工作日誌 | 照團隊改 |

## 五分鐘試跑

需要 Python 3 和 ffmpeg，不用安裝其他套件。

```bash
bash examples/make_demo.sh
```

這會把 [`examples/demo_short/lines.json`](examples/demo_short/lines.json) 的五句稿做成一支 22 秒、有配音的直式短片，再跑兩次關卡：

```
直式 1080x1920｜5 句｜配音：say
  s01   3.9 秒  RSI 到七十，你是不是馬上想賣？
  ...
完成：examples/demo_short/video.mp4（22.0 秒）

FAIL G15 [X1] approval.md 的 sha256 等於現在這支成片（改過片就要重新給人看）
沒過：13／15 關（另有 1 關沒查）
...
通過：14／15 關（另有 1 關沒查）
可以上傳： examples/demo_short/video.mp4
```

在 `lines.json` 的任一句加上「先講結論」，再跑一次，G06 會擋下來並指出是哪一句。

配音預設用系統內建語音（macOS 的 `say`、Linux 的 `espeak-ng`），要換成自己的聲音只改設定檔的一行，見 [04 配音](modules/04_配音.md)。G11 語音核對需要語音辨識工具，沒裝會顯示 SKIP。

## 套到你的頻道

1. 填 [`templates/channel.md`](templates/channel.md)。
2. 改 [`templates/gate.config.json`](templates/gate.config.json)：尺寸、片長、響度、片尾句、導流連結。
3. 清空 [`templates/禁用語句表.md`](templates/禁用語句表.md)，從你自己審片時刪掉的第一句開始加。
4. 複製 [`templates/規矩表.md`](templates/規矩表.md)，之後每條意見加一行。
5. 在 `templates/gate.config.json` 的 `video` 區塊改頻道名、配色、字型和配音指令。
6. 上傳腳本的第一行呼叫 `tools/require.py`。

## 目錄

```
CLAUDE.md    給 Claude 的工作說明：怎麼照這套流程做一支片
modules/     十個板塊的說明
templates/   可直接複製的範本和關卡設定
tools/       make_video.py（出片）、gate.py（發布關卡）、approve.py（記錄點頭）、require.py（上傳前核對）
examples/    一支示範短片的完整專案檔
docs/        流程圖和視覺化總覽頁
```

## 授權

MIT
