# Globe (Atlas game bot)

A Discord bot for **Atlas**, the geography word-chain game: players take turns naming places, and each place must start with the last letter of the previous one. It also has a flag quiz, a capital quiz, 1v1 duels, a duel against the bot, profiles, head-to-head records and leaderboards.

Commands: `/setup /atlasinfo /placecheck /reset /leaderboard /globalleaderboard /profile /h2h /challenge /challengebot /flaggame /capital /help /ping /botinfo /invite /inform /servers`

## Set it up
1. Go to https://discord.com/developers/applications, make a new application, open **Bot**, copy the token.
2. On the same page, turn on **Message Content Intent** (Privileged Gateway Intents). The game reads messages, so it will not work without it.
3. Install Python 3.10 or newer, then `pip install -r requirements.txt`.
4. Copy `.env.example` to `.env`, fill it in, and load it (or set the same names as environment variables): `DISCORD_TOKEN`, `OWNER_ID` (your Discord user id), optional `BOT_NAME`, and `GEO_USER_AGENT` (put your email in it, OpenStreetMap asks for that).
5. `python bot.py`
6. In Discord, use `/invite` (or the OAuth link from the developer portal with scopes `bot` and `applications.commands`) to add it to a server, then `/setup #channel`.

Check the rules code any time with `python test_rules.py` (no Discord needed).

## How it checks places
Countries and their capitals are built in (`data.py`). Any other place (cities, states, islands, seas...) is looked up once on OpenStreetMap's Nominatim service and remembered in `atlas.db`, so it is asked about at most once per place. If that service is down, the bot says it could not check instead of rejecting the move.

## Hosting on GitHub (the workflow in `.github/workflows/globe.yml`)
1. Make the repo **public**. A private repo only has 2000 free Actions minutes a month and the bot needs about 43000. Nothing secret is in the repo (the token is a secret, the saved database is encrypted).
2. Settings -> Secrets and variables -> Actions -> New repository secret: `DISCORD_TOKEN`, `OWNER_ID`, and `DB_KEY` (any long random text, it encrypts the saved database). Optional variable `GEO_USER_AGENT`.
3. Actions tab -> "Globe bot" -> Run workflow. After that it restarts itself: a run lasts about 5 hours 35 minutes, stops cleanly, and the next run (checked every 20 minutes) takes over.
4. The database lives encrypted on a branch called `data` (one commit, overwritten every 4 minutes and when a run ends), so scores and used places survive the restarts. Never delete that branch. If a run is cancelled or crashes you can lose at most the last 4 minutes.

Limits: the bot is offline for a minute or two at each switch, and GitHub does not intend Actions for hosting, so it can restrict the workflow or account. If that matters, run `python bot.py` on a small always-on server instead (keep `atlas.db`).

## Notes
- Duels and quizzes need a channel other than the main Atlas channel, one game per channel.
- Never commit `.env` or the token. If the token leaks, reset it in the developer portal.
