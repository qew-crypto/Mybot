import aiohttp
from config import TON_TO_RUB
import database as db


async def get_ton_to_rub() -> float:
    """Get current TON/RUB rate. Try CoinGecko, fallback to stored."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.coingecko.com/api/v3/simple/price?ids=the-open-network&vs_currencies=rub",
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    rate = data.get("the-open-network", {}).get("rub")
                    if rate:
                        await db.set_setting("ton_to_rub", str(rate))
                        return float(rate)
    except Exception:
        pass

    # Fallback
    stored = await db.get_setting("ton_to_rub")
    return float(stored) if stored else TON_TO_RUB


async def ton_to_rub(ton_amount: float) -> int:
    """Convert TON amount to RUB."""
    rate = await get_ton_to_rub()
    return round(ton_amount * rate)
