import re
import aiohttp
from config import GETGEMS_API_URL, BUYBACK_PERCENT, TON_TO_RUB
import database as db


# ─── Parse NFT URL ──────────────────────────────────────────────────

def parse_nft_url(url: str) -> dict:
    """Parse NFT URL and extract address info."""
    patterns = [
        r"getgems\.io/collection/([^/]+)/nft/([^/?]+)",
        r"getgems\.io/nft/([^/?]+)",
        r"fragment\.com/([^/?]+)",
        r"t\.me/nft/([^/?]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            groups = match.groups()
            return {
                "valid": True,
                "nft_address": groups[-1],
                "collection_address": groups[0] if len(groups) > 1 else None,
                "original_url": url,
            }

    return {"valid": False}


# ─── Fetch NFT Data from GetGems ────────────────────────────────────

async def fetch_nft_data(nft_address: str) -> dict | None:
    """Fetch NFT info from GetGems GraphQL API."""
    query = """
    query NftItemByAddress($address: String!) {
        nftItemByAddress(address: $address) {
            address
            name
            collection {
                name
                address
            }
            sale {
                price {
                    value
                }
            }
            owner {
                address
                name
            }
            attributes {
                trait_type
                value
            }
        }
    }
    """

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                GETGEMS_API_URL,
                json={"query": query, "variables": {"address": nft_address}},
                headers={"Content-Type": "application/json"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()

        nft = data.get("data", {}).get("nftItemByAddress")
        if not nft:
            return None

        # Extract price (in nanoTON)
        price = None
        sale_price = nft.get("sale", {})
        if sale_price:
            price_val = sale_price.get("price", {})
            if price_val:
                value = price_val.get("value")
                if value:
                    price = float(value) / 1e9

        # Extract rarity
        attributes = nft.get("attributes") or []
        rarity = "Common"
        for attr in attributes:
            if attr.get("trait_type", "").lower() in ("rarity", "редкость"):
                rarity = attr.get("value", "Common")
                break

        return {
            "address": nft.get("address"),
            "name": nft.get("name", "Unknown"),
            "collection": nft.get("collection", {}).get("name", "Unknown Collection"),
            "collection_address": nft.get("collection", {}).get("address"),
            "owner": nft.get("owner", {}).get("address") if nft.get("owner") else None,
            "owner_name": nft.get("owner", {}).get("name") if nft.get("owner") else None,
            "price": price,
            "rarity": rarity,
            "attributes": attributes,
        }
    except Exception as e:
        print(f"GetGems API error: {e}")
        return None


# ─── Fetch Floor Price ──────────────────────────────────────────────

async def fetch_floor_price(collection_address: str) -> float | None:
    """Fetch collection floor price from GetGems."""
    query = """
    query NftCollectionByAddress($address: String!) {
        nftCollectionByAddress(address: $address) {
            approximateFloorPrice
        }
    }
    """

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                GETGEMS_API_URL,
                json={"query": query, "variables": {"address": collection_address}},
                headers={"Content-Type": "application/json"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()

        collection = data.get("data", {}).get("nftCollectionByAddress")
        if not collection or not collection.get("approximateFloorPrice"):
            return None

        return float(collection["approximateFloorPrice"]) / 1e9
    except Exception as e:
        print(f"GetGems floor price error: {e}")
        return None


# ─── Full NFT Evaluation ────────────────────────────────────────────

async def evaluate_nft(url: str) -> dict:
    """Full NFT evaluation: parse, fetch, price."""
    parsed = parse_nft_url(url)
    if not parsed["valid"]:
        return {"success": False, "error": "invalid_link"}

    nft_data = await fetch_nft_data(parsed["nft_address"])
    if not nft_data:
        return {"success": False, "error": "nft_not_found"}

    # Get price
    price_ton = nft_data["price"]

    if not price_ton and nft_data.get("collection_address"):
        price_ton = await fetch_floor_price(nft_data["collection_address"])

    if not price_ton:
        return {"success": False, "error": "getgems_unavailable"}

    # Apply buyback percent
    buyback_pct_str = await db.get_setting("buyback_percent")
    buyback_pct = float(buyback_pct_str) if buyback_pct_str else BUYBACK_PERCENT

    ton_rub_str = await db.get_setting("ton_to_rub")
    ton_rub = float(ton_rub_str) if ton_rub_str else TON_TO_RUB

    buyback_ton = price_ton * buyback_pct
    buyback_rub = round(buyback_ton * ton_rub)

    return {
        "success": True,
        "data": {
            "address": nft_data["address"],
            "model": nft_data["name"],
            "collection": nft_data["collection"],
            "rarity": nft_data["rarity"],
            "owner": nft_data["owner"],
            "price_ton": round(price_ton, 2),
            "buyback_ton": round(buyback_ton, 2),
            "price_rub": buyback_rub,
        },
    }


# ─── Check NFT Owner ───────────────────────────────────────────────

async def check_nft_owner(nft_address: str) -> str | None:
    """Check current NFT owner address."""
    nft_data = await fetch_nft_data(nft_address)
    if not nft_data:
        return None
    return nft_data.get("owner")
