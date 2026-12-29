from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import httpx
import time

app = FastAPI(title="TradeBot BTC Data")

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
            r = await client.post(API, json=payload)
            r.raise_for_status()
            return r.json()
    except httpx.HTTPError as e:
        raise HTTPException(502, detail=str(e))

@app.get("/")
async def home():
    return {
        "status": "online",
        "service": "TradeBot BTC data",
        "real_trading": False
    }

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
