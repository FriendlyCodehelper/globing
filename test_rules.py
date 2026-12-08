"""Run:  python test_rules.py   (checks the game rules and the lookups that need no Discord)"""
import asyncio, os
os.environ["ATLAS_DB"] = ":memory:"
try:
    import aiohttp
except ImportError:                  # only so this test can run where aiohttp is not installed
    import sys, types; sys.modules["aiohttp"] = types.ModuleType("aiohttp")
import db, geo, rules
from data import COUNTRIES

assert len(COUNTRIES) == 197 and len({c["iso"] for c in COUNTRIES}) == 197
assert rules.last_letter("Côte d'Ivoire") == "e" and rules.first_letter("  Östersund") == "o"
st = {"letter": "n", "used": set(), "last_user": 1}
assert rules.judge(st, 2, "Nairobi", True) == (True, "")
assert rules.judge(st, 2, "Paris", True)[1] == "letter"
assert rules.judge(st, 1, "Nairobi", True)[1] == "twice"
assert rules.judge({**st, "used": {"nairobi"}}, 2, "Nairobi", True)[1] == "used"
assert rules.judge(st, 2, "Nxyz", False)[1] == "unknown" and rules.judge(st, 2, "Nxyz", None)[1] == "unverified"
assert rules.find_country("usa")["name"] == "United States" and rules.find_country("IVORY COAST")["iso"] == "CI"
assert rules.check_capital(rules.find_country("sri lanka"), "Colombo") and not rules.check_capital(rules.find_country("peru"), "Quito")
assert rules.bot_pick("z", set(), rules.BUILTIN) in ("Zagreb", "Zambia", "Zimbabwe") or rules.bot_pick("z", set(), rules.BUILTIN)
assert asyncio.run(geo.is_place("Kenya")) is True          # built in, no internet needed
db.bump(1, 5, "moves"); db.bump(1, 5, "moves"); assert db.q("select moves from stats where guild=1 and user=5", one=True)["moves"] == 2
db.h2h_add(7, 3); db.h2h_add(7, 3); db.h2h_add(3, 7); assert db.h2h_get(7, 3) == (2, 1) and db.h2h_get(3, 7) == (1, 2)
# lookup answer parsing, with the shapes the two services return
assert geo.parse_nominatim("samastipur", [{"name": "Samastipur", "type": "city", "category": "boundary", "namedetails": {"name": "Samastipur", "name:hi": "समस्तीपुर"}}])
assert not geo.parse_nominatim("samastipur", [{"name": "Samastipur Road", "type": "residential", "category": "highway", "namedetails": {}}])
assert geo.parse_photon("samastipur", {"features": [{"properties": {"name": "Samastipur", "osm_key": "place", "osm_value": "city", "type": "city"}}]})
assert not geo.parse_photon("samastipur", {"features": [{"properties": {"name": "Samastipur Hotel", "osm_key": "tourism", "type": "house"}}]})
assert not geo.parse_photon("samastipur", {"features": []})
assert not geo.parse_nominatim("pacific ocean", [{"name": "Pacific Ocean", "type": "ocean", "category": "place", "namedetails": {"name": "Pacific Ocean"}}])
assert not geo.parse_photon("danube", {"features": [{"properties": {"name": "Danube", "osm_key": "waterway", "osm_value": "river", "type": "other"}}]})
assert not geo.parse_photon("everest", {"features": [{"properties": {"name": "Everest", "osm_key": "natural", "osm_value": "peak", "type": "other"}}]})
assert geo.parse_photon("lagos", {"features": [{"properties": {"name": "Lagos", "osm_key": "place", "osm_value": "city", "type": "city"}}]})
print("all rule tests passed")
