"""Is this a real place? Countries and capitals are built in; everything else (cities, states, islands...) is looked up once on
OpenStreetMap's Nominatim service and remembered in the database. Returns True / False, or None when the lookup could not be made."""
import asyncio, aiohttp, os
import db
from rules import norm, BUILTIN

UA = os.environ.get("GEO_USER_AGENT", "AtlasDiscordBot/1.0 (contact: set GEO_USER_AGENT)")
PLACE_TYPES = {"country", "state", "region", "province", "county", "city", "town", "village", "municipality", "island", "islands",
               "archipelago", "continent", "state_district", "district", "borough", "city_district", "territory", "peninsula",
               "sea", "ocean", "bay", "strait", "lake", "mountain_range", "desert", "administrative"}
_gate = asyncio.Lock()
_last = 0.0


async def is_place(name):
    key = norm(name)
    if key in BUILTIN:
        return True
    row = db.q("select ok from placecache where key=?", (key,), one=True)
    if row is not None:
        return bool(row["ok"])
    global _last
    async with _gate:                       # Nominatim allows 1 request per second
        wait = 1.1 - (asyncio.get_event_loop().time() - _last)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            async with aiohttp.ClientSession(headers={"User-Agent": UA}) as s:
                async with s.get("https://nominatim.openstreetmap.org/search", timeout=aiohttp.ClientTimeout(total=8),
                                 params={"q": name, "format": "jsonv2", "limit": 5, "namedetails": 1, "accept-language": "en"}) as r:
                    if r.status != 200:
                        return None
                    res = await r.json()
        except Exception:
            return None
        finally:
            _last = asyncio.get_event_loop().time()
    ok = False
    for it in res:
        names = {norm(v) for v in (it.get("namedetails") or {}).values()} | {norm(it.get("name", ""))}
        kind = {it.get("type"), it.get("addresstype")}
        if key in names and (kind & PLACE_TYPES or it.get("category") in ("place", "boundary")):
            ok = True
            break
    db.q("insert or replace into placecache values(?,?,?)", (key, int(ok), name.strip()), write=True)
    return ok
