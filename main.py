
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import httpx
import time

app = FastAPI(title="TradeBot BTC Paper Trading")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

API = "https://api.hyperliquid.xyz/info"


async def get_data(payload):
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(API, json=payload)
            response.raise_for_status()
            return response.json()
    except httpx.HTTPError as error:
        raise HTTPException(502, detail=str(error))


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return HTML


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/btc/price")
async def btc_price():
    data = await get_data({"type": "allMids"})
    try:
        return {
            "symbol": "BTC",
            "price": float(data["BTC"]),
            "source": "Hyperliquid"
        }
    except (KeyError, ValueError, TypeError):
        raise HTTPException(502, detail="BTC price unavailable")


@app.get("/btc/candles")
async def btc_candles(interval: str = "5m", limit: int = 100):
    allowed = ["1m", "5m", "15m", "1h", "4h", "1d"]
    if interval not in allowed:
        raise HTTPException(400, detail="Invalid interval")

    limit = max(10, min(limit, 500))
    durations = {
        "1m": 60000,
        "5m": 300000,
        "15m": 900000,
        "1h": 3600000,
        "4h": 14400000,
        "1d": 86400000
    }

    end = int(time.time() * 1000)
    start = end - durations[interval] * limit

    candles = await get_data({
        "type": "candleSnapshot",
        "req": {
            "coin": "BTC",
            "interval": interval,
            "startTime": start,
            "endTime": end
        }
    })

    return {
        "symbol": "BTC",
        "interval": interval,
        "candles": candles
    }


HTML = r"""
<!DOCTYPE html>
<html lang="no">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#10151f">
<title>TradeBot BTC</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    padding: 18px;
    background: #10151f;
    color: #edf2fa;
    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
}
main { max-width: 760px; margin: auto; }
header { margin-bottom: 20px; }
h1 { margin: 0 0 5px; font-size: 25px; }
.sub { color: #8995a8; font-size: 13px; }
.card {
    background: #1a2230;
    border: 1px solid #2b3545;
    border-radius: 14px;
    padding: 16px;
    margin-bottom: 14px;
}
.label {
    color: #95a2b6;
    font-size: 12px;
    margin-bottom: 8px;
}
.price { font-size: 32px; font-weight: 700; }
.row {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    align-items: center;
}
.grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
}
.value { font-size: 21px; font-weight: 650; }
.green { color: #35d49a; }
.red { color: #ff6575; }
.muted { color: #95a2b6; }
.status { font-size: 12px; color: #95a2b6; }
canvas {
    width: 100%;
    height: 210px;
    display: block;
}
input, select {
    width: 100%;
    background: #101722;
    color: white;
    border: 1px solid #3a4658;
    border-radius: 9px;
    padding: 12px;
    font-size: 16px;
    margin: 7px 0 13px;
}
button {
    border: 0;
    border-radius: 9px;
    padding: 13px;
    color: white;
    font-size: 15px;
    font-weight: 650;
    width: 100%;
    cursor: pointer;
}
.long { background: #168b68; }
.short { background: #bd4558; }
.close { background: #39465a; margin-top: 12px; }
button:disabled { opacity: .4; }
.position { line-height: 1.8; }
.notice {
    color: #aab6c8;
    font-size: 12px;
    line-height: 1.5;
}
hr { border: 0; border-top: 1px solid #303b4c; margin: 14px 0; }
</style>
</head>
<body>
<main>
<header>
    <h1>TradeBot BTC</h1>
    <div class="sub">Paper trading · Hyperliquid market data · Kun simulering</div>
</header>

<section class="card">
    <div class="row">
        <div>
            <div class="label">BTC / USD</div>
            <div class="price" id="price">Laster...</div>
        </div>
        <div class="status" id="connection">Kobler til...</div>
    </div>
    <div class="sub" id="updated">Venter på markedsdata</div>
</section>

<section class="card">
    <div class="label">BTC – 5 minutters candles</div>
    <canvas id="chart" width="700" height="210"></canvas>
    <div class="sub" id="candleStatus">Henter historiske candles...</div>
</section>

<section class="grid">
    <div class="card">
        <div class="label">Virtuell saldo</div>
        <div class="value" id="balance">1,000.00 USDT</div>
    </div>
    <div class="card">
        <div class="label">Simulert P/L</div>
        <div class="value" id="pnl">0.00 USDT</div>
    </div>
</section>

<section class="card">
    <div class="label">Åpne simulert posisjon</div>
    <div class="label">Beløp i USDT (margin)</div>
    <input id="amount" type="number" min="1" step="1" value="50">
    <div class="label">Giring</div>
    <select id="leverage">
        <option value="1">1x</option>
        <option value="2">2x</option>
        <option value="3">3x</option>
        <option value="5">5x</option>
        <option value="10">10x</option>
    </select>
    <div class="grid">
        <button class="long" onclick="openPosition('LONG')">ÅPNE LONG</button>
        <button class="short" onclick="openPosition('SHORT')">ÅPNE SHORT</button>
    </div>
    <div class="notice" style="margin-top:12px">
        Simulert handel. Giring øker både mulig gevinst og mulig tap.
        Ingen ekte ordre blir sendt.
    </div>
</section>

<section class="card">
    <div class="label">Aktiv posisjon</div>
    <div id="position" class="position muted">Ingen åpen posisjon</div>
    <button class="close" id="closeButton" onclick="closePosition()" disabled>
        LUKK POSISJON
    </button>
</section>

<section class="card">
    <div class="row">
        <div class="label">Tilkobling</div>
        <div class="status" id="source">Datakilde: Hyperliquid</div>
    </div>
    <div class="notice">
        Pris og candles oppdateres automatisk. Simulert saldo og posisjon
        lagres i denne nettleseren på denne enheten.
    </div>
</section>
</main>

<script>
const STORAGE_KEY = "tradebot_paper_v1";
let price = null;
let candles = [];
let state = loadState();

function loadState() {
    try {
        const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
        if (saved && Number.isFinite(saved.balance)) return saved;
    } catch (e) {}
    return { balance: 1000, position: null };
}

function saveState() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function money(value) {
    return Number(value).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function currentPnl() {
    if (!state.position || !price) return 0;
    const p = state.position;
    const direction = p.side === "LONG" ? 1 : -1;
    return p.margin * p.leverage * direction *
        (price - p.entry) / p.entry;
}

function render() {
    document.getElementById("balance").textContent =
        money(state.balance) + " USDT";

    const pnl = currentPnl();
    const pnlEl = document.getElementById("pnl");
    pnlEl.textContent = (pnl >= 0 ? "+" : "") + money(pnl) + " USDT";
    pnlEl.className = "value " + (pnl >= 0 ? "green" : "red");

    const pos = state.position;
    const posEl = document.getElementById("position");
    const closeBtn = document.getElementById("closeButton");

    if (!pos) {
        posEl.textContent = "Ingen åpen posisjon";
        posEl.className = "position muted";
        closeBtn.disabled = true;
    } else {
        posEl.innerHTML =
            "<b class='" + (pos.side === "LONG" ? "green" : "red") + "'>" +
            pos.side + "</b><br>" +
            "Inngangspris: $" + money(pos.entry) + "<br>" +
            "Margin: " + money(pos.margin) + " USDT<br>" +
            "Giring: " + pos.leverage + "x<br>" +
            "Posisjonsverdi: " +
            money(pos.margin * pos.leverage) + " USDT<br>" +
            "Urealisert P/L: <b class='" +
            (pnl >= 0 ? "green" : "red") + "'>" +
            (pnl >= 0 ? "+" : "") + money(pnl) + " USDT</b>";
        posEl.className = "position";
        closeBtn.disabled = !price;
    }
}

function openPosition(side) {
    if (!price) {
        alert("Venter på BTC-pris.");
        return;
    }
    if (state.position) {
        alert("Du har allerede en åpen posisjon.");
        return;
    }

    const margin = Number(document.getElementById("amount").value);
    const leverage = Number(document.getElementById("leverage").value);

    if (!Number.isFinite(margin) || margin <= 0) {
        alert("Skriv inn et gyldig beløp.");
        return;
    }
    if (margin > state.balance) {
        alert("Du har ikke nok virtuell saldo.");
        return;
    }

    state.balance -= margin;
    state.position = {
        side: side,
        entry: price,
        margin: margin,
        leverage: leverage
    };

    saveState();
    render();
}

function closePosition() {
    if (!state.position || !price) return;

    const pnl = currentPnl();
    state.balance += state.position.margin + pnl;
    state.position = null;

    saveState();
    render();
}

async function loadPrice() {
    try {
        const response = await fetch("/btc/price", {cache: "no-store"});
        if (!response.ok) throw new Error("HTTP " + response.status);
        const data = await response.json();
        price = Number(data.price);

        if (!Number.isFinite(price)) throw new Error("Ugyldig pris");

        document.getElementById("price").textContent = "$" +
            price.toLocaleString("en-US", {maximumFractionDigits: 2});
        document.getElementById("connection").textContent = "● Tilkoblet";
        document.getElementById("connection").className = "status green";
        document.getElementById("updated").textContent =
            "Sist oppdatert: " + new Date().toLocaleTimeString("no-NO");

        render();
    } catch (error) {
        document.getElementById("connection").textContent = "Tilkoblingsfeil";
        document.getElementById("connection").className = "status red";
    }
}

async function loadCandles() {
    try {
        const response = await fetch(
            "/btc/candles?interval=5m&limit=60",
            {cache: "no-store"}
        );
        if (!response.ok) throw new Error("HTTP " + response.status);
        const data = await response.json();
        candles = data.candles || [];
        drawChart();
        document.getElementById("candleStatus").textContent =
            candles.length + " candles mottatt · 5m";
    } catch (error) {
        document.getElementById("candleStatus").textContent =
            "Kunne ikke hente candles: " + error.message;
    }
}

function drawChart() {
    const canvas = document.getElementById("chart");
    const ctx = canvas.getContext("2d");
    const w = canvas.width;
    const h = canvas.height;
    ctx.clearRect(0, 0, w, h);

    if (!candles.length) {
        ctx.fillStyle = "#95a2b6";
        ctx.fillText("Ingen candle-data", 15, 30);
        return;
    }

    const lows = candles.map(c => Number(c.l));
    const highs = candles.map(c => Number(c.h));
    const min = Math.min(...lows);
    const max = Math.max(...highs);
    const range = max - min || 1;
    const pad = 12;
    const chartH = h - 24;
    const step = (w - 24) / candles.length;

    ctx.strokeStyle = "#344154";
    ctx.lineWidth = 1;
    for (let i = 0; i < 4; i++) {
        const y = pad + i * chartH / 3;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
    }

    candles.forEach((c, i) => {
        const open = Number(c.o);
        const close = Number(c.c);
        const high = Number(c.h);
        const low = Number(c.l);
        const x = 12 + i * step + step / 2;
        const y = v => pad + (max - v) / range * chartH;
        const up = close >= open;

        ctx.strokeStyle = up ? "#35d49a" : "#ff6575";
        ctx.fillStyle = ctx.strokeStyle;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(x, y(high));
        ctx.lineTo(x, y(low));
        ctx.stroke();

        const bodyTop = Math.min(y(open), y(close));
        const bodyHeight = Math.max(2, Math.abs(y(open) - y(close)));
        ctx.fillRect(x - Math.max(1, step * .3), bodyTop,
            Math.max(2, step * .6), bodyHeight);
    });
}

loadPrice();
loadCandles();
setInterval(loadPrice, 10000);
setInterval(loadCandles, 60000);
</script>
</body>
</html>
"""

