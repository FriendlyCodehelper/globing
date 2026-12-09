"""Atlas: a geography word-chain Discord bot (discord.py 2.x).  Run:  python bot.py   (needs DISCORD_TOKEN, see README.md)"""
import asyncio, os, platform, random, time
import discord
from discord import app_commands
from discord.ext import commands

import db, geo
from data import COUNTRIES
from rules import (BUILTIN, BY_CAP, BY_NAME, bot_pick, check_capital, find_country, first_letter, judge, last_letter, norm)

TOKEN = os.environ.get("DISCORD_TOKEN", "")
OWNER_ID = int(os.environ.get("OWNER_ID", "0") or 0)
NAME = os.environ.get("BOT_NAME", "Globe")
GREEN, RED, BLUE, GOLD = 0x2ECC71, 0xE74C3C, 0x3498DB, 0xF1C40F
START = time.time()

intents = discord.Intents.default()
intents.message_content = True            # switch this on in the developer portal: Bot -> Privileged Gateway Intents
bot = commands.Bot(command_prefix="!atlas-unused ", intents=intents, help_command=None, activity=discord.CustomActivity("Exploring the world 🌍"))
guild_locks = {}
busy_channels = set()                      # channels with a duel or quiz running


def emb(title, desc="", color=BLUE, **kw):
    return discord.Embed(title=title, description=desc, color=color, **kw)


def letter_text(l):
    return l.upper() if l else "any letter"


# ------------------------------------------------------------------ the word chain
@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} in {len(bot.guilds)} servers")


@bot.event
async def setup_hook():
    await bot.tree.sync()
    mins = float(os.environ.get("RUN_MINUTES", "0") or 0)       # set by the GitHub workflow: stop cleanly before the 6 hour job limit
    if mins:
        async def stopper():
            await asyncio.sleep(mins * 60)
            print("RUN_MINUTES reached, stopping so the next run can take over")
            await bot.close()
        asyncio.create_task(stopper())


@bot.event
async def on_guild_join(g):
    ch = g.system_channel or next((c for c in g.text_channels if c.permissions_for(g.me).send_messages), None)
    if ch:
        await ch.send(embed=emb(f"Hey there! Thanks for adding {NAME}!",
            "I run **Atlas**, a geography word-chain game for your server!\n\n**How it works:**\nPlayers take turns naming places. Each place must "
            "start with the **last letter** of the previous one.\nExample: London → Nairobi → Istanbul → Lagos ...\n\n**Getting started:**\n"
            "1. Use `/setup #channel` to pick a channel for the game\n2. Have players type place names in that channel\n3. That's it, I'll handle the rest!\n\n"
            "Use `/help` to see all commands and rules.", GREEN))


@bot.event
async def on_message(m):
    if m.author.bot or not m.guild:
        return
    g = db.guild(m.guild.id)
    if not g["channel"] or m.channel.id != g["channel"] or m.channel.id in busy_channels:
        return
    text = m.content.strip()
    if not text or "\n" in text or len(text) > 60 or len(text.split()) > 6 or text.startswith(("http", "/", "!", ".", "-", "(")):
        return                                # normal chat, not a move
    lock = guild_locks.setdefault(m.guild.id, asyncio.Lock())
    async with lock:
        g = db.guild(m.guild.id)
        state = {"letter": g["letter"], "used": db.used_set(m.guild.id), "last_user": g["last_user"]}
        ok, why = judge(state, m.author.id, text, True)       # cheap checks first, so only fitting words are looked up online
        if not ok:
            return await refuse(m, why, g["letter"])
        valid = await geo.is_place(text)
        ok, why = judge(state, m.author.id, text, valid)
        if not ok:
            return await refuse(m, why, g["letter"])
        name = BUILTIN.get(norm(text)) or text.strip().title()
        nxt = last_letter(name)
        db.q("insert or ignore into used values(?,?)", (m.guild.id, norm(text)), write=True)
        db.q("update guild set letter=?, last_place=?, last_user=?, moves_round=moves_round+1 where id=?",
             (nxt, name, m.author.id, m.guild.id), write=True)
        db.bump(m.guild.id, m.author.id, "moves")
        n = g["moves_round"] + 1
        e = emb(f"✅ {name}", f"Next place must start with **{nxt.upper()}**\n*Moves this round: {n}*", GREEN)
        e.set_footer(text=f"by {m.author.display_name}")
        await m.channel.send(embed=e)


async def say_to(m, text):
    """Reply to the message and remove the reply after 6 seconds. If Discord refuses a reply (the bot may lack the Read Message History
    permission), fall back to a normal message that mentions the player, and print the reason so it shows in the log."""
    try:
        return await m.channel.send(text, reference=m.to_reference(fail_if_not_exists=False), mention_author=False, delete_after=6)
    except discord.HTTPException as e:
        print(f"reply failed ({e.status} {e.code}): {e.text}", flush=True)
    try:
        return await m.channel.send(f"{m.author.mention} {text}", delete_after=6)
    except discord.HTTPException as e:
        print(f"send failed ({e.status} {e.code}): {e.text}. The bot needs Send Messages in this channel.", flush=True)


async def refuse(m, why, letter):
    """A wrong move does not count: react with a cross and reply to that message, then remove the reply after 6 seconds."""
    try:
        await m.add_reaction("⚠️" if why == "unverified" else "❌")
    except discord.HTTPException as e:
        print(f"reaction failed ({e.status} {e.code}): {e.text}", flush=True)
    msg = {"unverified": "I could not check that place right now, try again in a moment.",
           "letter": f"This place is invalid, it has to start with **{letter_text(letter)}**.", "used": "This place was already used.",
           "twice": "You can't go twice in a row, let someone else play.", "unknown": "This place is invalid, I don't know it."}.get(why)
    if msg:
        await say_to(m, msg)
    if why != "unverified":
        asyncio.create_task(delete_later(m, 6))


async def delete_later(m, secs):
    """Remove the player's wrong message too (the bot needs the Manage Messages permission in the channel)."""
    await asyncio.sleep(secs)
    try:
        await m.delete()
    except discord.NotFound:
        pass
    except discord.HTTPException as e:
        print(f"could not delete the wrong message ({e.status} {e.code}): give the bot Manage Messages in this channel", flush=True)


# ------------------------------------------------------------------ setup and info
@bot.tree.command(name="setup", description="Set the channel where Atlas will be played")
@app_commands.describe(channel="The channel for the game")
@app_commands.guild_only()
@app_commands.checks.has_permissions(manage_guild=True)
async def setup(i: discord.Interaction, channel: discord.TextChannel):
    db.guild(i.guild_id)
    db.q("update guild set channel=? where id=?", (channel.id, i.guild_id), write=True)
    await i.response.send_message(embed=emb("Atlas is ready", f"Atlas will be played in {channel.mention}. Anyone can type the first place!", GREEN))
    await channel.send(embed=emb("Atlas starts here", "Type a place name to begin. The next one must start with its last letter.", BLUE))


@bot.tree.command(name="atlasinfo", description="Show current game status and the last place used")
@app_commands.guild_only()
async def atlasinfo(i: discord.Interaction):
    g = db.guild(i.guild_id)
    ch = f"<#{g['channel']}>" if g["channel"] else "not set (use /setup)"
    e = emb("Atlas status", color=BLUE)
    e.add_field(name="Channel", value=ch)
    e.add_field(name="Last place", value=g["last_place"] or "none yet")
    e.add_field(name="Next letter", value=letter_text(g["letter"]).upper())
    e.add_field(name="Moves this round", value=str(g["moves_round"]))
    await i.response.send_message(embed=e)


@bot.tree.command(name="placecheck", description="Check if a place has been used in Atlas on this server")
@app_commands.guild_only()
async def placecheck(i: discord.Interaction, place: str):
    used = norm(place) in db.used_set(i.guild_id)
    await i.response.send_message(embed=emb("Already used" if used else "Not used yet", f"**{place}** " + ("has been used." if used else "is still free."),
                                            RED if used else GREEN))


class Confirm(discord.ui.View):
    def __init__(self, uid):
        super().__init__(timeout=30)
        self.uid, self.ok = uid, False

    async def interaction_check(self, i):
        return i.user.id == self.uid

    @discord.ui.button(label="Yes, wipe it", style=discord.ButtonStyle.danger)
    async def yes(self, i, b):
        self.ok = True
        await i.response.edit_message(content="Wiping...", view=None)
        self.stop()

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def no(self, i, b):
        await i.response.edit_message(content="Cancelled.", view=None)
        self.stop()


@bot.tree.command(name="reset", description="Wipe everything including the game state AND all previously used places")
@app_commands.guild_only()
@app_commands.checks.has_permissions(manage_guild=True)
async def reset(i: discord.Interaction):
    v = Confirm(i.user.id)
    await i.response.send_message("This clears the current letter, the round counter and every used place. Scores stay. Sure?", view=v, ephemeral=True)
    await v.wait()
    if v.ok:
        db.q("delete from used where guild=?", (i.guild_id,), write=True)
        db.q("update guild set letter='', last_place='', last_user=0, moves_round=0 where id=?", (i.guild_id,), write=True)
        await i.edit_original_response(content="Done. The next player can start with any place.")
        await i.channel.send(embed=emb("Atlas was reset", "Fresh start: type any place.", GOLD))


# ------------------------------------------------------------------ stats
def rank(rows, uid):
    mine = next((r["n"] for r in rows if r["user"] == uid), 0)
    return 1 + sum(1 for r in rows if r["n"] > mine)


@bot.tree.command(name="leaderboard", description="Show the Atlas leaderboard for this server")
@app_commands.guild_only()
async def leaderboard(i: discord.Interaction):
    rows = db.q("select user, moves from stats where guild=? and moves>0 order by moves desc limit 10", (i.guild_id,))
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"{medals[n] if n < 3 else str(n + 1) + '.'} <@{r['user']}> — {r['moves']} moves" for n, r in enumerate(rows)]
    total = db.q("select coalesce(sum(moves),0) t from stats where guild=?", (i.guild_id,), one=True)["t"]
    await i.response.send_message(embed=emb("🏆 Atlas Leaderboard", "\n".join(lines) or "Nobody has played yet.", GOLD).set_footer(text=f"Total moves across all rounds: {total}"))


@bot.tree.command(name="globalleaderboard", description="Show the top Atlas players across all servers")
async def globalleaderboard(i: discord.Interaction):
    rows = db.q("select user, sum(moves) n from stats group by user having n>0 order by n desc limit 10")
    medals = ["🥇", "🥈", "🥉"]
    lines = [f"{medals[n] if n < 3 else str(n + 1) + '.'} <@{r['user']}> — {r['n']} moves" for n, r in enumerate(rows)]
    await i.response.send_message(embed=emb("🌍 Global Atlas Leaderboard", "\n".join(lines) or "Nobody has played yet.", GOLD))


@bot.tree.command(name="profile", description="View a player's stats")
@app_commands.guild_only()
async def profile(i: discord.Interaction, user: discord.Member = None):
    u = user or i.user
    s = db.q("select * from stats where guild=? and user=?", (i.guild_id, u.id), one=True)
    mv, fo, fa, co, ca = (s["moves"], s["flag_ok"], s["flag_all"], s["cap_ok"], s["cap_all"]) if s else (0, 0, 0, 0, 0)
    srv = db.q("select user, moves n from stats where guild=?", (i.guild_id,))
    glb = db.q("select user, sum(moves) n from stats group by user")
    pct = lambda a, b: f"{round(100 * a / b)}%" if b else "0%"
    e = emb(f"🌍 {u.display_name}", color=BLUE)
    e.add_field(name="📖 Atlas", value=f"**Total Moves:** {mv}", inline=False)
    e.add_field(name="🚩 Flag Game", value=f"**Correct Answers:** {fo}\n**Accuracy:** {pct(fo, fa)}")
    e.add_field(name="🏛️ Capital Game", value=f"**Correct Answers:** {co}\n**Accuracy:** {pct(co, ca)}")
    e.add_field(name="🏆 Rankings", value=f"**Server Rank:** #{rank(srv, u.id)}\n**Global Rank:** #{rank(glb, u.id)}", inline=False)
    e.set_thumbnail(url=u.display_avatar.url)
    await i.response.send_message(embed=e)


@bot.tree.command(name="h2h", description="See your head-to-head record against another player")
async def h2h(i: discord.Interaction, user: discord.User):
    a, b = db.h2h_get(i.user.id, user.id)
    await i.response.send_message(embed=emb("⚔️ Head to head", f"{i.user.mention} **{a}** — **{b}** {user.mention}", BLUE))


# ------------------------------------------------------------------ 1v1 duels
class Accept(discord.ui.View):
    def __init__(self, target):
        super().__init__(timeout=60)
        self.target, self.answer = target, None

    async def interaction_check(self, i):
        return i.user.id == self.target.id

    @discord.ui.button(label="Accept", style=discord.ButtonStyle.success)
    async def yes(self, i, b):
        self.answer = True
        await i.response.edit_message(view=None)
        self.stop()

    @discord.ui.button(label="Decline", style=discord.ButtonStyle.secondary)
    async def no(self, i, b):
        self.answer = False
        await i.response.edit_message(view=None)
        self.stop()


async def duel(ch, p1, p2):
    """p2 = None means the bot plays. 20 seconds per move, a wrong place or a timeout loses. Returns the winner (user, or None for the bot)."""
    busy_channels.add(ch.id)
    used, letter, cur, order = set(), "", p1, [p1, p2]
    pool = dict(BUILTIN)
    try:
        await ch.send(embed=emb("⚔️ Atlas duel", f"{p1.mention} starts. Type any place within **20 seconds**. A wrong or used place does not count, you can try again. Running out of time loses.", BLUE))
        while True:
            other = order[1] if cur is order[0] else order[0]
            if cur is None:                                   # the bot's turn
                await asyncio.sleep(1.5)
                pick = bot_pick(letter, used, pool)
                if not pick:
                    await ch.send(embed=emb("🏁 I'm out of places", f"{other.mention} wins the duel!", GREEN))
                    return other
                used.add(norm(pick)); letter = last_letter(pick)
                await ch.send(embed=emb(f"🤖 {pick}", f"{other.mention}, next place starts with **{letter.upper()}**", BLUE))
                cur = other
                continue
            end = asyncio.get_event_loop().time() + 20
            while True:
                left = end - asyncio.get_event_loop().time()
                try:
                    m = await bot.wait_for("message", check=lambda x: x.author.id == cur.id and x.channel.id == ch.id, timeout=max(left, 0.1))
                except asyncio.TimeoutError:
                    await ch.send(embed=emb("⏰ Time's up", f"{cur.mention} ran out of time. {other.mention if other else 'I'} win!", RED))
                    return other
                t = m.content.strip()
                state = {"letter": letter, "used": used, "last_user": 0}
                ok, why = judge(state, cur.id, t, True)
                if ok:
                    ok, why = judge(state, cur.id, t, await geo.is_place(t))
                if ok:
                    await m.add_reaction("✅"); name = BUILTIN.get(norm(t)) or t.title()
                    used.add(norm(t)); letter = last_letter(name); cur = other
                    if cur is not None:
                        await ch.send(f"{cur.mention} your place starts with **{letter.upper()}**", delete_after=8)
                    break
                await refuse(m, why, letter)          # wrong or used: it does not count and the timer keeps running
    finally:
        busy_channels.discard(ch.id)


async def finish_duel(i, a, b, winner):
    if b is not None and winner is not None:
        db.h2h_add(winner.id, (a if winner is b else b).id)


@bot.tree.command(name="challenge", description="Challenge someone to a 1v1 Atlas duel")
@app_commands.guild_only()
async def challenge(i: discord.Interaction, user: discord.Member):
    g = db.guild(i.guild_id)
    if user.bot or user.id == i.user.id:
        return await i.response.send_message("Pick another person.", ephemeral=True)
    if i.channel_id in busy_channels or i.channel_id == g["channel"]:
        return await i.response.send_message("Use a different channel for duels (not the main Atlas channel, and one duel per channel).", ephemeral=True)
    v = Accept(user)
    await i.response.send_message(f"{user.mention}, {i.user.mention} challenges you to a 1v1 Atlas duel!", view=v)
    await v.wait()
    if not v.answer:
        return await i.followup.send("Challenge declined or ignored.")
    w = await duel(i.channel, i.user, user)
    await finish_duel(i, i.user, user, w)


@bot.tree.command(name="challengebot", description="Play a 1v1 Atlas duel against the bot")
@app_commands.guild_only()
async def challengebot(i: discord.Interaction):
    g = db.guild(i.guild_id)
    if i.channel_id in busy_channels or i.channel_id == g["channel"]:
        return await i.response.send_message("Use a different channel for duels (not the main Atlas channel, and one duel per channel).", ephemeral=True)
    await i.response.send_message("Duel against the bot, here we go!")
    await duel(i.channel, i.user, None)


# ------------------------------------------------------------------ flag and capital quizzes
class StopView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.event = asyncio.Event()

    @discord.ui.button(label="Stop Game", style=discord.ButtonStyle.danger)
    async def stop_game(self, i, b):
        await i.response.send_message("Stopping after this one.", ephemeral=True)
        self.event.set()


async def quiz(i, kind):
    ch = i.channel
    if ch.id in busy_channels or ch.id == db.guild(i.guild_id)["channel"]:
        return await i.response.send_message("Use a different channel for quizzes (not the main Atlas channel, and one game per channel).", ephemeral=True)
    busy_channels.add(ch.id)
    flag = kind == "flag"
    try:
        stop = StopView()
        intro = ("I'll show a flag and you have **10 seconds** to type the country name.\nFirst correct answer gets the point. Good luck!"
                 if flag else "I'll name a country and you have **10 seconds** to type its capital.\nFirst correct answer gets the point. Good luck!")
        await i.response.send_message(embed=emb("🌍 " + ("Flag Game — Starting!" if flag else "Capital Game — Starting!"), intro + "\n\nUse the **Stop Game** button to end at any time.", BLUE), view=stop)
        order, n, missed, scores, shown = random.sample(COUNTRIES, len(COUNTRIES)), 0, 0, {}, 0
        for c in order:
            if stop.event.is_set() or missed >= 3:
                break
            n += 1; shown += 1
            e = emb(f"🚩 Flag #{n} — What country is this?" if flag else f"🏛️ Round {n} — What is the capital of {c['name']}?", color=BLUE)
            if flag:
                e.set_image(url=f"https://flagcdn.com/w320/{c['iso'].lower()}.png")
                e.set_footer(text="Type the country name! • 10 seconds on the clock")
            else:
                e.set_footer(text="Type the capital! • 10 seconds on the clock")
            await ch.send(embed=e)
            end, won = asyncio.get_event_loop().time() + 10, None
            while won is None:
                left = end - asyncio.get_event_loop().time()
                if left <= 0 or stop.event.is_set():
                    break
                try:
                    m = await bot.wait_for("message", check=lambda x: x.channel.id == ch.id and not x.author.bot, timeout=min(left, 1))
                except asyncio.TimeoutError:
                    continue
                guess = m.content.strip()
                good = (find_country(guess) is c) if flag else check_capital(c, guess)
                db.bump(i.guild_id, m.author.id, "flag_all" if flag else "cap_all")
                if good:
                    won = m.author
                    db.bump(i.guild_id, m.author.id, "flag_ok" if flag else "cap_ok")
                    scores[won.id] = scores.get(won.id, 0) + 1
                    await m.add_reaction("✅")
                    await ch.send(embed=emb(f"✅ {won.display_name} got it!", f"It was **{c['name'] if flag else c['capital']}**! 🎉\n{won.mention} now has **{scores[won.id]}** point{'s' if scores[won.id] != 1 else ''}.", GREEN))
            if won is None and not stop.event.is_set():
                missed += 1
                await ch.send(embed=emb("⏰ Time's up", f"It was **{c['name'] if flag else c['capital']}**.", RED))
            elif won is not None:
                missed = 0
        board = "\n".join(f"<@{u}> — {p}" for u, p in sorted(scores.items(), key=lambda x: -x[1])) or "No points were scored this game."
        why = "stopped by a player" if stop.event.is_set() else "nobody answered the last 3"
        await ch.send(embed=emb("🏁 " + ("Flag" if flag else "Capital") + " Game Over!", f"{board}\n\n{shown} shown • {why}", GOLD))
    finally:
        busy_channels.discard(ch.id)


@bot.tree.command(name="flaggame", description="Start a flag guessing game — spot the flag, type the country!")
@app_commands.guild_only()
async def flaggame(i: discord.Interaction):
    await quiz(i, "flag")


@bot.tree.command(name="capital", description="Start a capital city quiz — I name a country, you type its capital!")
@app_commands.guild_only()
async def capital(i: discord.Interaction):
    await quiz(i, "capital")


# ------------------------------------------------------------------ bot info
@bot.tree.command(name="help", description="Show all Atlas commands and how to play")
async def help_(i: discord.Interaction):
    e = emb(f"{NAME} — Atlas help", "**How to play:** name places in the Atlas channel. Each place must start with the **last letter** of the previous one. "
            "No repeats, and you can't play twice in a row. Countries, cities, states, islands and more all count.", BLUE)
    e.add_field(name="Game", value="`/setup` pick the channel\n`/atlasinfo` status\n`/placecheck` was it used?\n`/reset` start over", inline=False)
    e.add_field(name="Modes", value="`/challenge` 1v1 duel\n`/challengebot` duel vs the bot\n`/flaggame` flag quiz\n`/capital` capital quiz", inline=False)
    e.add_field(name="Stats", value="`/profile` `/leaderboard` `/globalleaderboard` `/h2h`", inline=False)
    e.add_field(name="Other", value="`/ping` `/botinfo` `/invite` `/inform`", inline=False)
    await i.response.send_message(embed=e)


@bot.tree.command(name="ping", description="Check the bot's latency and connection status")
async def ping(i: discord.Interaction):
    t = time.perf_counter()
    await i.response.send_message("Pinging...")
    rt = round((time.perf_counter() - t) * 1000)
    e = emb("🏓 Pong!", color=RED if rt > 400 else GREEN)
    e.add_field(name="Roundtrip Latency", value=f"{rt}ms")
    e.add_field(name="WebSocket Heartbeat", value=f"{round(bot.latency * 1000)}ms")
    e.add_field(name="Status", value="✅ Online")
    e.set_footer(text=f"{NAME} — Geography Word Chain Game")
    await i.edit_original_response(content=None, embed=e)


@bot.tree.command(name="botinfo", description=f"Show stats about the bot")
async def botinfo(i: discord.Interaction):
    up = int(time.time() - START)
    e = emb(f"{NAME} stats", color=BLUE)
    e.add_field(name="Servers", value=str(len(bot.guilds)))
    e.add_field(name="Moves played", value=str(db.q("select coalesce(sum(moves),0) t from stats", one=True)["t"]))
    e.add_field(name="Uptime", value=f"{up // 3600}h {up % 3600 // 60}m")
    e.add_field(name="Versions", value=f"Python {platform.python_version()} • discord.py {discord.__version__}")
    await i.response.send_message(embed=e)


@bot.tree.command(name="invite", description="Get the invite link to add the bot to your server")
async def invite(i: discord.Interaction):
    p = discord.Permissions(send_messages=True, embed_links=True, add_reactions=True, read_message_history=True, view_channel=True, use_application_commands=True)
    await i.response.send_message(f"Add {NAME} to your server: {discord.utils.oauth_url(bot.user.id, permissions=p, scopes=['bot', 'applications.commands'])}", ephemeral=True)


@bot.tree.command(name="inform", description="Send a suggestion or report an issue directly to the bot owner")
@app_commands.checks.cooldown(1, 60)
async def inform(i: discord.Interaction, message: str):
    if not OWNER_ID:
        return await i.response.send_message("The owner has not set up messages yet.", ephemeral=True)
    owner = await bot.fetch_user(OWNER_ID)
    where = i.guild.name if i.guild else "DM"
    await owner.send(embed=emb("📩 Feedback", message[:1500], BLUE).set_footer(text=f"from {i.user} ({i.user.id}) in {where}"))
    await i.response.send_message("Sent to the owner, thank you!", ephemeral=True)


@bot.tree.command(name="servers", description="(Owner only) List all servers the bot is in")
async def servers(i: discord.Interaction):
    if i.user.id != OWNER_ID:
        return await i.response.send_message("Owner only.", ephemeral=True)
    lines = [f"{g.name} — {g.member_count} members" for g in sorted(bot.guilds, key=lambda g: -g.member_count)]
    await i.response.send_message("\n".join(lines)[:1900] or "none", ephemeral=True)


@bot.tree.error
async def on_error(i: discord.Interaction, err):
    msg = "You need the Manage Server permission for that." if isinstance(err, app_commands.MissingPermissions) else \
          f"Slow down, try again in {int(err.retry_after)}s." if isinstance(err, app_commands.CommandOnCooldown) else "Something went wrong."
    if not isinstance(err, (app_commands.MissingPermissions, app_commands.CommandOnCooldown)):
        print("command error:", repr(err))
    try:
        if i.response.is_done():
            await i.followup.send(msg, ephemeral=True)
        else:
            await i.response.send_message(msg, ephemeral=True)
    except Exception:
        pass


if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Set the DISCORD_TOKEN environment variable first (see README.md).")
    bot.run(TOKEN)
