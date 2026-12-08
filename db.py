import sqlite3, threading, os

PATH = os.environ.get("ATLAS_DB", "atlas.db")
_lock = threading.Lock()
_c = sqlite3.connect(PATH, check_same_thread=False)
_c.row_factory = sqlite3.Row
_c.executescript("""
create table if not exists guild(id integer primary key, channel integer, letter text default '', last_place text default '',
  last_user integer default 0, moves_round integer default 0);
create table if not exists used(guild integer, key text, primary key(guild, key));
create table if not exists stats(guild integer, user integer, moves integer default 0, flag_ok integer default 0, flag_all integer default 0,
  cap_ok integer default 0, cap_all integer default 0, primary key(guild, user));
create table if not exists h2h(a integer, b integer, a_wins integer default 0, b_wins integer default 0, primary key(a, b));
create table if not exists placecache(key text primary key, ok integer, name text);
""")


def q(sql, args=(), one=False, write=False):
    with _lock:
        cur = _c.execute(sql, args)
        if write:
            _c.commit()
            return cur.rowcount
        rows = cur.fetchall()
    return (rows[0] if rows else None) if one else rows


def guild(gid):
    q("insert or ignore into guild(id) values(?)", (gid,), write=True)
    return q("select * from guild where id=?", (gid,), one=True)


def used_set(gid):
    return {r["key"] for r in q("select key from used where guild=?", (gid,))}


def bump(gid, uid, col, n=1):
    assert col in ("moves", "flag_ok", "flag_all", "cap_ok", "cap_all")
    q("insert or ignore into stats(guild,user) values(?,?)", (gid, uid), write=True)
    q(f"update stats set {col}={col}+? where guild=? and user=?", (n, gid, uid), write=True)


def h2h_add(winner, loser):
    a, b = sorted((winner, loser))
    q("insert or ignore into h2h(a,b) values(?,?)", (a, b), write=True)
    q("update h2h set a_wins=a_wins+? , b_wins=b_wins+? where a=? and b=?", (1 if winner == a else 0, 1 if winner == b else 0, a, b), write=True)


def h2h_get(x, y):
    a, b = sorted((x, y))
    r = q("select * from h2h where a=? and b=?", (a, b), one=True)
    if not r:
        return 0, 0
    return (r["a_wins"], r["b_wins"]) if x == a else (r["b_wins"], r["a_wins"])
