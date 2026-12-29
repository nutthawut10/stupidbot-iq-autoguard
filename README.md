# StupidBot IQ Auto-Guard v1.0.0

**IQ Option Automated Trading Bot, Hard Daily Stop-Loss / Take-Profit Guard, Real Historical Backtest Lab & Break-Even / Martingale Math Suite**  
โปรแกรมบอทเทรด IQ Option อัตโนมัติ พร้อมระบบตัดขาดทุน/ทำกำไรรายวันอัตโนมัติ (Hard SL/TP Guard), เบรกเกอร์หยุดเมื่อแพ้ติดกัน, ห้องทดลอง Backtest บนแท่งเทียนจริง และห้องคำนวณคณิตศาสตร์ Payout & Martingale แบบโอเพนซอร์สฟรี 100% (MIT) โดย **Stupid Bot (`@nutthawut10`)**

[![Release v1.0.0](https://img.shields.io/badge/Release-v1.0.0%20Windows%20Portable%20%2B%20.exe-EA580C?style=flat-square)](https://github.com/nutthawut10/stupidbot-iq-autoguard/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-047857?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](requirements.txt)
[![Zero-Login Demo](https://img.shields.io/badge/Demo%20Mode-Zero%20Login%20Ready-1C1917?style=flat-square)](#core-features--ฟีเจอร์หลัก)

> **Works Immediately Out-of-the-Box (Zero Login Required!) / เริ่มใช้งานได้ทันทีโดยไม่ต้องล็อกอิน**  
> Double-click the `.exe` or run `python launcher.py` to launch in **Demo Live Sim Mode (`$10,000` Virtual Practice Balance)** streaming real 1m/5m/15m market candles (`BTC/USD`, `EUR/USD`, `ETH/USD`, `SOL/USD`, `XAU/USD Gold`, `XRP/USD`). When you optionally connect your real **IQ Option** account, StupidBot **ALWAYS defaults to `PRACTICE`** first, requires typing `ENABLE REAL ACCOUNT` verbatim before unlocking `REAL`, and **NEVER persists your password to disk or SQLite**.

---

## Dashboard Screenshots / ภาพหน้าจอโปรแกรมจริง (`v1.0.0`)

### 1. Auto-Bot & Hard Daily SL/TP Live Guard (บอทเทรดอัตโนมัติ + มาตรวัด SL/TP สด)
![Auto-Bot & Hard Daily SL/TP Live Guard](docs/screenshots/01_autobot_live_guard.png)
*Zero-Login Demo Live Sim (`$10,000`) + Optional Practice-First IQ Option Connector, 3 transparent beginner-safe strategies, Hard Daily TP/SL Gauge, Max Consecutive Losses circuit breaker, Min Payout Gate (`>= 80%`), and 1-Click Emergency STOP.*

### 2. Real Historical Strategy Backtest Lab — Equity Curve & Strategy Comparison (ทดสอบกลยุทธ์จริง)
![Strategy Backtest Lab — Equity Curve & Strategy Comparison](docs/screenshots/02_backtest_equity_bars.png)
*Zero-lookahead simulation across 500–1,000 real live candles comparing **Auto-Guard** vs **No-SL** vs **Random 50/50** vs **Martingale 2.2x** on identical market data with direct data labels.*

### 3. Outcome Breakdown Donut & 24-Hour UTC+7 Thailand Win-Rate Heatmap (สัดส่วนชนะ/แพ้ และ Heatmap เวลาไทย)
![Outcome Donut & 24-Hour UTC+7 Hourly Heatmap](docs/screenshots/03_donut_hourly_heatmap.png)
*WIN/LOSS/TIE outcome breakdown vs Break-Even benchmark and 24-hour UTC+7 (`00:00–23:00 ICT`) hourly win-rate matrix to spot favorable and noisy trading windows.*

### 4. Break-Even Payout & Anti-Martingale Math Lab (คณิตศาสตร์จุดคุ้มทุน & กับดักทบไม้ Martingale)
![Break-Even & Martingale Math Lab](docs/screenshots/04_breakeven_martingale_lab.png)
*Interactive fixed-payout Break-Even calculator (`WR = 1 / (1 + Payout)`) and exact Markov losing-streak escalation proving how Martingale blows up accounts while Fixed Flat Stake survives.*

### 5. Persistent SQLite Trade Journal & Formula-Safe Export (สมุดบันทึกประวัติการเทรด & ส่งออก CSV/JSON)
![Persistent SQLite Trade Journal & Export](docs/screenshots/05_trade_journal_export.png)
*Saved locally to `data/iq_autoguard.db` next to the `.exe` with strategy/mode/outcome filters, summary KPIs, Excel formula-injection-neutralized CSV export (`= + - @ \t \r \n`), and JSON export.*

### 6. Bilingual TH / EN Interface & Security Overview (รองรับภาษาไทย / อังกฤษครบทุกหน้า)
![English Mode & About Modal](docs/screenshots/06_about_en_mode.png)
*Instant 1-click Thai (`TH`) / English (`EN`) toggle, local bundled `Prompt` (400–900) fonts + local ECharts (zero external CDN tracking), and localhost-only `127.0.0.1` security.*

---

## Download & Quick Start / ดาวน์โหลดและเริ่มต้นใช้งาน

> **[Download Latest Release (`v1.0.0`) on GitHub Releases →](https://github.com/nutthawut10/stupidbot-iq-autoguard/releases/latest)**

| Channel / ช่องทาง | Best For / เหมาะสำหรับ | Release File / แพ็กเกจ | Size |
| :--- | :--- | :--- | :---: |
| **Option 1A: Windows 10/11 Portable `.zip`** *(Recommended / แนะนำ)* | Fastest startup (~3s), **zero `%TEMP%` self-extraction**, lowest Windows Defender false-positive rate | [`StupidBot_IQ_AutoGuard_v1.0.0_Portable_Win64.zip`](https://github.com/nutthawut10/stupidbot-iq-autoguard/releases/latest) | `18.23 MB` |
| **Option 1B: Windows 10/11 Single-File `.exe`** | 1-file portable convenience, double-click launch with zero Python install | [`StupidBot_IQ_AutoGuard_v1.0.0.exe`](https://github.com/nutthawut10/stupidbot-iq-autoguard/releases/latest) | `18.23 MB` |
| **Option 2: Open-Source Python (`start.bat` / GitHub)** | 100% auditable source code, macOS/Linux, or custom strategy tinkering | `git clone https://github.com/nutthawut10/stupidbot-iq-autoguard.git` | Source |

### Verified `v1.0.0` SHA-256 Checksums (`SHA256SUMS.txt`)
```text
d39559ccfeaabe6150f9a1f9f34df09812657f8bbe2307c1d88a2fda67a35b16  StupidBot_IQ_AutoGuard_v1.0.0_Portable_Win64.zip
e0b4996f93eab5546a817b5a6f4f37d7a65ebf5db407679a2333e72a7813af49  StupidBot_IQ_AutoGuard_v1.0.0.exe
```

Verify in Windows PowerShell before running:
```powershell
(Get-FileHash .\StupidBot_IQ_AutoGuard_v1.0.0_Portable_Win64.zip -Algorithm SHA256).Hash.ToLower()
(Get-FileHash .\StupidBot_IQ_AutoGuard_v1.0.0.exe -Algorithm SHA256).Hash.ToLower()
```

### Windows 10/11 Quick Start (Portable `.zip` or `.exe`)
1. Download **`StupidBot_IQ_AutoGuard_v1.0.0_Portable_Win64.zip`** *(recommended)* or **`StupidBot_IQ_AutoGuard_v1.0.0.exe`** into any writable folder (e.g., `D:\StupidBot_IQ_AutoGuard\`).
2. If using the Portable `.zip`, extract the entire folder (keep `_internal\` alongside the `.exe`), then double-click **`StupidBot_IQ_AutoGuard_v1.0.0.exe`**.
3. Your default browser opens automatically at `http://127.0.0.1:8050` (strictly loopback-only — zero Windows Defender Firewall popups; auto-picks a free port in `8050–8065`). Your SQLite trade journal is saved locally to `data\iq_autoguard.db`.

### Run from Source (Windows / macOS / Linux)
```bash
git clone https://github.com/nutthawut10/stupidbot-iq-autoguard.git
cd stupidbot-iq-autoguard
pip install -r requirements.txt
python launcher.py
```
- **Windows 1-click source launcher:** double-click `start.bat`
- **macOS / Linux shortcut:** `chmod +x start.sh && ./start.sh`
- **Headless / custom port:** `python launcher.py --no-browser --port 8058`
- **Run full automated pytest suite:** `python -m pytest -q`

---

## Core Features / ฟีเจอร์หลัก

1. **Tab 1 — Auto-Bot & Live Guard (บอทเทรดอัตโนมัติ + SL/TP)**
   - **Dual Connection Mode:** Zero-Login **Demo Live Sim** (`$10,000` virtual Practice balance on live Binance 1m/5m/15m candles) + **Real IQ Option API Connector** (native HTTPS/WebSocket with 2FA detection + optional `iqoptionapi` adapter, automatic `PRACTICE` default, explicit `ENABLE REAL ACCOUNT` gate for `REAL`).
   - **3 Transparent Beginner-Safe Strategies:**
     1. `trend_pullback` *(Default Recommended)* — **EMA 20 / EMA 50 Trend Pullback + RSI(14) + Confirmation Candle**
     2. `bb_rsi_adx` — **Bollinger Bands(20, 2.0) + RSI(14) Extreme + ADX(<25) Sideways Filter**
     3. `confluence_guard` — **Dual Confluence Guard** (4-layer trend + momentum + band zone + ADX + payout filter)
   - **Hard Risk Guards (Core Safety Engine):**
     - **Daily Take Profit (`$`)** — automatically halts the bot (`DAILY_TP_HIT`) and locks daily profit.
     - **Daily Stop Loss (`$`)** — automatically halts the bot (`DAILY_SL_HIT`) to protect capital.
     - **Max Consecutive Losses Circuit Breaker** (default `3`) — halts tilt/bad-regime streaks (`MAX_CONSEC_LOSSES`).
     - **Minimum Payout Gate (`>= 80%`)** — blocks entries when broker payout ruins expectancy.
     - **Fixed Flat Stake (`$1–$500`, default `$10`)** — NO reckless Martingale!
     - **Trade Cooldown (`1–15 min`)** + **1-Click Emergency STOP**.

2. **Tab 2 — Strategy Backtest Lab (ทดสอบกลยุทธ์จริง)**
   - Fetches **500–1,000 real 1m/5m/15m candles** and runs strict **zero-lookahead** fixed-expiry tests comparing all 3 strategies + `No-SL` + `Random 50/50` + **`Martingale 2.2x`** blowup comparison, plus a 24-hour UTC+7 Win-Rate Heatmap.

3. **Tab 3 — Break-Even & Martingale Math Lab (คณิตศาสตร์ Payout & ความเสี่ยง)**
   - Interactive Payout (`65%–95%`) vs Break-Even Win Rate (`WR_BE = 100 / (1 + Payout)`) and exact Markov consecutive-loss probability table proving why Martingale wipes accounts while Flat Stake survives.

4. **Tab 4 — Persistent SQLite Trade Journal & Export (ประวัติการเทรด & บันทึก)**
   - Persistent local SQLite database (`data/iq_autoguard.db`) with strategy/mode/outcome filtering, KPI summary, formula-safe CSV export, and JSON export.

---

## Windows SmartScreen & Security Transparency / ความโปร่งใสเรื่อง Windows SmartScreen และความปลอดภัย

### ภาษาไทย (คำอธิบายอย่างตรงไปตรงมา 100%)
- **ทำไม Windows SmartScreen อาจขึ้นหน้าต่างสีฟ้าเตือนตอนเปิดไฟล์ `.exe`?**  
  `StupidBot IQ Auto-Guard` เป็น **โปรแกรมโอเพนซอร์สแจกฟรี 100% (MIT License)** โดยนักพัฒนาอิสระ จึงยังไม่ได้ซื้อใบรับรองดิจิทัลเชิงพาณิชย์ (*EV Code-Signing Certificate* ซึ่งมีค่าใช้จ่ายสูงทุกปี) ระบบ Microsoft Defender SmartScreen จึงแจ้งเตือนไฟล์ `.exe` โอเพนซอร์สที่เพิ่งออกใหม่ว่าเป็น *"Unknown publisher"* โดยอัตโนมัติ
- **วิธีเปิดใช้งานอย่างปลอดภัยใน 2 ขั้นตอน:**  
  เมื่อหน้าต่าง *"Windows protected your PC"* ปรากฏขึ้น ให้กด **`More info` (ข้อมูลเพิ่มเติม)** → จากนั้นกด **`Run anyway` (เรียกใช้ต่อไป)**
- **ทำไมเราถึงแนะนำรุ่น `Portable_Win64.zip` (`--onedir`) เป็นตัวเลือกหลัก?**  
  รุ่น Portable ไม่ต้องแตกไฟล์ชั่วคราวลง `%TEMP%` ทุกครั้งที่เปิด จึงเปิดเร็ว (~3 วินาที) และลดโอกาสแจ้งเตือนเท็จ (False Positive) ได้ดีที่สุด ทุกบิลด์สร้างด้วย `--noupx` + `app.manifest` (`asInvoker` ไม่ขอสิทธิ์ Administrator) + `version_info.txt` + `certifi` และผูกพอร์ตเฉพาะ `127.0.0.1` ทำให้ไม่เด้งแจ้งเตือน Windows Firewall
- **ตรวจสอบความบริสุทธิ์ได้ 100%:**  
  เทียบค่า **SHA-256** กับ `SHA256SUMS.txt` ด้านบน หรือโคลนซอร์สโค้ด Python มาอ่านทุกบรรทัดและรันตรงผ่าน `start.bat` (`python launcher.py`) ได้ทันที

### English (Honest Security Transparency)
- **Why may Windows SmartScreen warn on open-source `.exe` releases?**  
  StupidBot IQ Auto-Guard is a **100% free MIT open-source project** distributed without a paid commercial EV Code-Signing certificate. Microsoft Defender SmartScreen routinely flags newly published unsigned open-source Windows binaries as *"Unknown publisher"* until download reputation builds.
- **2-Step Launch:** When *"Windows protected your PC"* appears, click **`More info`** → **`Run anyway`**.
- **Lowest False-Positive Distribution:**
  1. **Portable `.zip` (`--onedir`, Recommended):** Zero `%TEMP%` self-extraction, ~3s launch, built with `--noupx`, standard-user `asInvoker` manifest (zero UAC admin prompts), complete PE `VERSIONINFO` (`Stupid Bot (@nutthawut10)`), bundled `certifi` CA roots, and strict `127.0.0.1` loopback binding (zero Firewall prompts).
  2. **Verify SHA-256:** Match your download against `SHA256SUMS.txt` above.
  3. **Run Directly from Source (`start.bat`):** Audit every line of Python/JS in this repository and run via `python launcher.py`.

---

## Security & Privacy Architecture / ความปลอดภัยของข้อมูลและบัญชี

- **Zero Password Persistence:** Optional IQ Option email/password stay strictly in RAM for login, are cleared from the browser DOM immediately after submit, are NEVER saved to disk/SQLite, and are scrubbed from every error/log string (`scrub_sensitive_text`).
- **Practice-First Safety Gate:** Every IQ Option connection automatically selects `PRACTICE`. Unlocking `REAL` requires typing `ENABLE REAL ACCOUNT` verbatim.
- **Strict Localhost Binding (`127.0.0.1`):** Loopback-only server bind with localhost-only CORS regex prevents external LAN/WAN exposure.
- **Input & Export Hardening:** Pydantic v2 `ConfigDict(allow_inf_nan=False)` rejects `NaN`/`Infinity` cleanly with HTTP `422` (zero HTTP `500`s), strict asset/strategy allowlists return HTTP `400`, all dynamic DOM text uses `escapeHtml()`, and exported CSV cells neutralize leading formula triggers (`=`, `+`, `-`, `@`, `\t`, `\r`, `\n`).

---

## Build Standalone `.exe` & Portable `.zip` from Source

```bash
pip install -r requirements.txt pyinstaller
python build_exe.py                  # Builds BOTH .exe + Portable .zip + SHA256SUMS.txt
python build_exe.py --mode portable  # Portable folder .zip only (--onedir --noupx)
python build_exe.py --mode onefile   # Single-file .exe only (--onefile --noupx)
```

---

## Risk Disclaimer & License / คำเตือนความเสี่ยงและสัญญาอนุญาต

- **High-Risk Trading & Regulatory Transparency:** Fixed-Time / Binary Options trading carries an **extremely high risk of rapid capital loss**. Offshore binary-options platforms are **not licensed by the Thailand SEC (`ก.ล.ต.`)**, and weekend OTC feeds are broker-internal rather than open-exchange prices. No automated strategy or technical indicator guarantees future profits. Always test thoroughly in **Demo Live Sim** or **IQ Option PRACTICE** mode first, use small fixed flat stakes (`<= 1%`), strictly obey your Daily Stop Loss, and NEVER risk funds you cannot afford to lose. This project is provided strictly for educational and research purposes and is **NOT financial advice**.
- **License:** Released under the **[MIT License](LICENSE)** — free to audit, use, modify, and share.
- **Creator:** Nutthawut Meekla — **Stupid Bot (`@nutthawut10`)** · [YouTube @nutthawut10](https://www.youtube.com/@nutthawut10) · [GitHub @nutthawut10](https://github.com/nutthawut10)
