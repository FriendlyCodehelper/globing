#!/usr/bin/env bash
# Runs the bot on GitHub Actions. The database is kept encrypted on the "data" branch (one commit, overwritten every few minutes),
# because a GitHub runner forgets everything when it stops. Needs secrets DISCORD_TOKEN, OWNER_ID, DB_KEY.
set -u
export ATLAS_DB="$PWD/atlas.db"
if git ls-remote --exit-code origin data >/dev/null 2>&1; then
  git fetch -q origin data && git show FETCH_HEAD:atlas.db.enc > atlas.db.enc \
    && openssl enc -d -aes-256-cbc -pbkdf2 -in atlas.db.enc -out atlas.db -pass env:DB_KEY && echo "database restored" || echo "no database restored"
fi
save() {
  python ci/snapshot.py atlas.db snap.db && openssl enc -aes-256-cbc -pbkdf2 -salt -in snap.db -out atlas.db.enc -pass env:DB_KEY || return
  rm -rf /tmp/d && git init -q /tmp/d && cp atlas.db.enc /tmp/d/ && (cd /tmp/d && git checkout -q -b data && git add . \
    && git -c user.name=globe-bot -c user.email=globe-bot@users.noreply.github.com commit -qm "database snapshot" \
    && git push -qf "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" data) && echo "database saved" || echo "save failed"
}
START=$(date +%s)
python bot.py & BOT=$!
trap 'kill $BOT 2>/dev/null; wait $BOT 2>/dev/null; save; exit 0' TERM INT
while kill -0 $BOT 2>/dev/null; do
  sleep 240 & wait $!
  kill -0 $BOT 2>/dev/null && save
done
save
# if the bot stopped almost at once (for example a wrong token), wait before the next run is started so it cannot loop fast
[ $(( $(date +%s) - START )) -lt 180 ] && sleep 120
exit 0
