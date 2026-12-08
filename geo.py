"""Is this a real place? Countries and capitals are built in; everything else (cities, states, islands...) is looked up online and
remembered in the database, so each place is asked about once. Two free OpenStreetMap-based services are tried in turn
(Nominatim, then Photon). Returns True / False, or None when no service could answer."""
import asyncio, os
import aiohttp
import db
from rules import norm, BUILTIN

DEFAULT_UA = "GlobeAtlasDiscordBot/1.0 (https://github.com/FriendlyCodehelper/globing)"
UA = (os.environ.get("GEO_USER_AGENT") or "").strip() or DEFAULT_UA      # an empty variable must not become an empty User-Agent
PLACE_TYPES = {"country", "state", "region", "province", "county", "city", "town", "village", "municipality", "island", "islands",
               "archipelago", "continent", "state_district", "district", "borough", "city_district", "territory",
               "administrative", "locality", "hamlet", "suburb",
               "quarter", "neighbourhood", "isolated_dwelling", "county_district", "metropolitan_area", "capital"}
# natural features do not count in the game: no rivers, mountains, seas, oceans, lakes and so on, even when the map data files them under "place"
NATURAL = {"sea", "ocean", "bay", "strait", "lake", "river", "stream", "water", "mountain", "mountain_range", "peak", "volcano", "glacier",
           "desert", "valley", "cape", "peninsula", "reef", "beach", "forest", "wood", "wetland", "canal", "waterway", "natural"}
_gate = asyncio.Lock()
_last = 0.0


def parse_nominatim(key, res):
    for it in res or []:
        names = {norm(v) for v in (it.get("namedetails") or {}).values()} | {norm(it.get("name", ""))}
        kind = {it.get("type"), it.get("addresstype")}
        if kind & NATURAL or it.get("category") in ("natural", "waterway"):
            continue
        if key in names and (kind & PLACE_TYPES or it.get("category") in ("place", "boundary")):
            return True
    return False


def parse_photon(key, data):
    for f in (data or {}).get("features", []):
        p = f.get("properties", {})
        if {p.get("osm_value"), p.get("type")} & NATURAL or p.get("osm_key") in ("natural", "waterway"):
            continue
        names = {norm(v) for k, v in p.items() if k == "name" or k.startswith("name:")} | {norm(p.get("name", ""))}
        if key in names and (p.get("osm_key") in ("place", "boundary") or p.get("type") in PLACE_TYPES or p.get("osm_value") in PLACE_TYPES):
            return True
    return False


async def _get(session, url, params):
    try:
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as r:
            if r.status != 200:
                print(f"geo: {url} answered HTTP {r.status}", flush=True)
                return None
            return await r.json(content_type=None)
    except Exception as e:
        print(f"geo: {url} failed: {e!r}", flush=True)
        return None


async def is_place(name):
    key = norm(name)
    if key in BUILTIN:
        return True
    row = db.q("select ok from placecache where key=?", (key,), one=True)
    if row is not None:
        return bool(row["ok"])
    global _last
    answers = []
    async with _gate:                       # one lookup at a time, at least 1.1 seconds apart (Nominatim's rule)
        wait = 1.1 - (asyncio.get_event_loop().time() - _last)
        if wait > 0:
            await asyncio.sleep(wait)
        async with aiohttp.ClientSession(headers={"User-Agent": UA, "Accept-Language": "en"}) as s:
            res = await _get(s, "https://nominatim.openstreetmap.org/search",
                             {"q": name, "format": "jsonv2", "limit": 5, "namedetails": 1, "accept-language": "en"})
            if res is not None:
                answers.append(parse_nominatim(key, res))
            if not answers or not answers[0]:
                res = await _get(s, "https://photon.komoot.io/api/", {"q": name, "limit": 6, "lang": "en"})
                if res is not None:
                    answers.append(parse_photon(key, res))
        _last = asyncio.get_event_loop().time()
    if not answers:
        print(f"geo: could not check {name!r}, no service answered", flush=True)
        return None
    ok = any(answers)
    db.q("insert or replace into placecache values(?,?,?)", (key, int(ok), name.strip()), write=True)
    return ok
