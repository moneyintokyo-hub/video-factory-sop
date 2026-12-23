# 給 Claude 的工作說明

這個倉庫是一套影片製作流程。使用者說「幫我做一支影片」的時候，照下面的順序做。全程用使用者的語言回覆。

## 第一次使用

1. 確認有 Python 3 和 ffmpeg：`python3 --version && ffmpeg -version | head -1`。沒有就告訴使用者怎麼裝，不要自己改系統設定。
2. 讀 `templates/channel.md`。還是空白範本的話，問使用者三件事再幫他填：頻道講什麼、觀眾是誰、片尾固定說哪一句。
3. 把片尾那一句寫進 `templates/gate.config.json` 的 `outro_signature`，頻道名寫進 `video.brand`，導流連結的網域寫進 `desc_top_must_contain`。
4. 跑一次 `bash examples/make_demo.sh`，確認這台電腦做得出片。

## 做一支影片

每支片一個資料夾：`videos/<日期>_<短名>/`。直式短片在資料夾裡放一個 `SHORT` 檔（內容隨意），橫式長片不放。

| 步驟 | 做什麼 | 產出 | 先讀 |
|---|---|---|---|
| 1 | 跟使用者確認主題和長度；查資料，每個數字記下出處 | `sources.md`（至少一個網址） | `modules/02_選題.md` |
| 2 | 寫逐句稿，一句一個畫面，每句 25 字以內，最後一句帶片尾固定句 | `lines.json` | `modules/03_腳本.md`、`templates/禁用語句表.md` |
| 3 | 寫前 60 秒靠什麼留人 | `鉤子表.md`（要有 0–30、30–60 兩段） | `templates/鉤子表.md` |
| 4 | 寫標題和說明，說明前三行放導流連結 | `youtube_meta.txt` | `modules/07_封面標題.md`、`templates/youtube_meta.txt` |
| 5 | 出片 | `video.mp4` | `python3 tools/make_video.py videos/<資料夾>` |
| 6 | 過關卡，哪一關沒過就改哪裡，改完從步驟 5 重跑 | 關卡輸出 | `python3 tools/gate.py videos/<資料夾>` |
| 7 | 把成片路徑給使用者看，等他回話 | | |
| 8 | 使用者說可以之後，記下他的原話 | `approval.md` | `python3 tools/approve.py videos/<資料夾> "原話"` |
| 9 | 再過一次關卡，全過會寫出報告 | `gate_report.json` | `python3 tools/gate.py videos/<資料夾>` |

`lines.json` 的格式：

```json
[
 {"id": "s01", "text": "畫面上的字"},
 {"id": "s02", "text": "畫面上寫 RSI", "say": "配音唸相對強弱指標", "image": "img/chart.png"}
]
```

`say` 和 `image` 可以省略。`image` 是相對於影片資料夾的路徑，會鋪滿當背景。

## 一定要守的規矩

- 步驟 7 之前不准寫 `approval.md`。點頭的只能是使用者本人，原話照抄。
- 成片改過一個位元組，之前的點頭就失效，要重新給使用者看。
- 不上傳。上傳由使用者自己做，或他明確說要你做；上傳腳本第一行先呼叫 `tools/require.py`。
- 關卡沒過不准改關卡程式或設定來讓它過。使用者要求放寬才改設定，並在 `templates/規矩表.md` 記一行。
- 腳本裡的數字都要在 `sources.md` 找得到出處。查不到就不要寫。
- G11（語音核對）顯示 SKIP 時要告訴使用者這一關沒查。

## 使用者提意見的時候

1. 先改這支片。
2. 把意見記進 `templates/規矩表.md`：日期、原話、怎麼檢查。
3. 同一個意見第二次出現：能用正規式抓的，加進 `templates/禁用語句表.md`；要看成片才知道的，在 `tools/gate.py` 加一關。

## 換掉其中一塊

- **換聲音**：在 `templates/gate.config.json` 的 `video.tts_cmd` 填一行指令，`{text}` 是要唸的字、`{out}` 是輸出的 wav 路徑。其他步驟不用動。
- **換畫面**：用任何工具產出 `video.mp4` 放進影片資料夾就好，關卡只看成片，不管它怎麼做出來的。見 `modules/05_畫面.md`。
- **換檢查**：尺寸、片長、響度、片尾句都在 `templates/gate.config.json`；禁用語句在 `templates/禁用語句表.md`。
- 每個板塊文件最後都有一節「換成你的頻道」。
