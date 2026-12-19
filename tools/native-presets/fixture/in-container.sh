#!/usr/bin/env bash
set -euo pipefail
export HOME=/scratch/profile DISPLAY=:99 XDG_CACHE_HOME=/scratch/profile/.cache
export LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
userdata="$HOME/.kodi/userdata"
mkdir -p "$userdata"/{keymaps,Database}
cp /harness/guisettings.xml "$userdata/"
cp /fixture/{sources.xml,keymap.xml} "$userdata/"
mv "$userdata/keymap.xml" "$userdata/keymaps/tiredeye-fixture.xml"
cp /fixture/readme-keymap.xml "$userdata/keymaps/tiredeye.xml"
cp "/harness/seed-$DBVER.db" "$userdata/Database/MyVideos$DBVER.db"
if [[ "$LANE" == piers ]]; then
    sha256sum /app/lib/kodi/kodi.bin > /scratch/kodi-bin.sha256
else
    sha256sum /usr/lib/x86_64-linux-gnu/kodi/kodi.bin > /scratch/kodi-bin.sha256
fi
Xvfb :99 -screen 0 1280x720x24 -nolisten tcp -ac >/scratch/xvfb.log 2>&1 &
xvfb_pid=$!
kodi_pid=
cleanup() {
    if [[ -n "$kodi_pid" ]]; then kill "$kodi_pid" 2>/dev/null || true; fi
    kill "$xvfb_pid" 2>/dev/null || true
    if [[ -f "$HOME/.kodi/temp/kodi.log" ]]; then
        cp "$HOME/.kodi/temp/kodi.log" "/scratch/kodi-latest.log"
    fi
}
trap cleanup EXIT
for _ in {1..50}; do
    if xdpyinfo -display :99 >/dev/null 2>&1; then break; fi
    sleep .2
done
start_kodi() {
    local stage=$1 exit_code=0
    bash /harness/kodi.sh "$LANE" fixture >"/scratch/kodi-std-$stage.log" 2>&1 &
    kodi_pid=$!
    for _ in {1..160}; do
        if python3 /harness/send-rpc.py JSONRPC.Ping '{}' 2>/dev/null | grep -q pong; then
            return
        fi
        if ! kill -0 "$kodi_pid" 2>/dev/null; then
            wait "$kodi_pid" || exit_code=$?
            kodi_pid=
            printf 'Kodi exited with status %s before JSON-RPC was ready (%s)\n' \
                "$exit_code" "$stage" | tee /scratch/startup-failure
            return 1
        fi
        sleep .25
    done
    printf 'Kodi JSON-RPC did not become ready (%s)\n' "$stage" | tee /scratch/startup-failure
    return 1
}

finish_kodi() {
    for _ in {1..90}; do
        if ! kill -0 "$kodi_pid" 2>/dev/null; then break; fi
        sleep .2
    done
    if kill -0 "$kodi_pid" 2>/dev/null; then
        echo 'FAIL Kodi did not exit after Application.Quit'
        exit 1
    fi
    wait "$kodi_pid"
    kodi_pid=
    if [[ -n $(find /scratch /tmp -maxdepth 6 -name 'kodi_crashlog*' -print -quit) ]]; then
        echo 'FAIL Kodi generated a crash log'
        exit 1
    fi
    cp "$HOME/.kodi/temp/kodi.log" "/scratch/kodi-$1.log"
    echo "PASS native Kodi clean exit ($1)"
}

start_kodi first
python3 -u -B /fixture/check.py
finish_kodi first
start_kodi restart
COLD_START=1 python3 -u -B /fixture/check.py
finish_kodi restart
