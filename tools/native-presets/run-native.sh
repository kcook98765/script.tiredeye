#!/usr/bin/env bash
# Use existing local images, with private profiles and X displays.
set -euo pipefail
root=$(cd -- "$(dirname -- "$0")" && pwd)
reference=$(realpath -e "${TIREDEYE_REFERENCE:?Set TIREDEYE_REFERENCE to the stock Kodi Lab harness}")
mode=${TIREDEYE_MODE:-presets}
case "$mode" in presets|upgrade-shared|upgrade-window) ;; *) exit 2 ;; esac
dist=${TIREDEYE_DIST:-$root/../../dist/local8}
candidate=$(realpath -e "${TIREDEYE_CANDIDATE:-$dist/script.tiredeye-0.1.6~local8.zip}")
archive=$(basename "$candidate")
version=0.1.6~local8
[[ "$archive" == "script.tiredeye-$version.zip" ]]
read -r digest listed < "$candidate.sha256"
[[ "$digest" =~ ^[0-9a-f]{64}$ && "$listed" == "$archive" ]]
printf '%s  %s\n' "$digest" "$candidate" | sha256sum -c -
if [[ "$mode" != presets ]]; then
    local7=$(realpath -e "${TIREDEYE_LOCAL7:?Set TIREDEYE_LOCAL7 to the qualified baseline ZIP}")
    printf '%s  %s\n' 3f201b951de256214158c225f07fc2b246300c501419211177d65a01fcbc01f9 "$local7" | sha256sum -c -
fi
evidence=${TIREDEYE_EVIDENCE:-$dist/evidence}
mkdir -p "$evidence"
evidence=$(realpath -e "$evidence")
if (($# == 0)); then set -- omega matrix nexus piers; fi
failure=0
for lane in "$@"; do
    case "$lane" in
        matrix) db=119; image=sha256:20b99e482dbc321f6f3a1ae5f5723c7380a4094f0f44d5e8e9af8aa621805223 ;;
        nexus) db=121; image=sha256:7d672a38b4bbfcbcbd0fe2e60968e894436ee20ecb1c0bd6443e2850d8afd6e3 ;;
        omega|piers) db=131; image=sha256:cc7dabe7d25a1559f254d55adc420afd874713d44ae06311e041a4c07d5792f1 ;;
        *) exit 2 ;;
    esac
    case "$lane" in
        matrix) image=${TIREDEYE_MATRIX_IMAGE:-$image} ;;
        nexus) image=${TIREDEYE_NEXUS_IMAGE:-$image} ;;
        omega) image=${TIREDEYE_OMEGA_IMAGE:-$image} ;;
        piers) image=${TIREDEYE_PIERS_IMAGE:-$image} ;;
    esac
    phase=$mode
    out=$(mktemp -d "$evidence/$lane-$phase.XXXXXX")
    printf '%s %s\n' "$lane" "$phase" > "$out/lane"
    printf 'Evidence %s\n' "$out"
    sha256sum "$candidate" "$reference/seed-$db.db" "$reference/guisettings.xml" \
        "$reference/"{kodi.sh,key.py,send-rpc.py,screenshot.py} "$root/run-native.sh" \
        "$root/fixture/"{check.py,in-container.sh,keymap.xml,readme-keymap.xml,setting_probe.py,sources.xml} \
        > "$out/input.sha256"
    (cd "$reference" && find media -type f -print0 | sort -z | xargs -0 sha256sum) \
        > "$out/media.sha256"
    mounts=()
    if [[ "$phase" != presets ]]; then
        sha256sum "$local7" >> "$out/input.sha256"
        mounts+=(--mount "type=bind,source=$local7,target=/packages/script.tiredeye-0.1.6~local7.zip,readonly")
    fi
    if ! docker image inspect --format '{{.Id}}' "$image" > "$out/image-id" 2> "$out/result.log"; then
        cat "$out/result.log"
        printf 'BLOCKED Docker socket or local image unavailable\n' | tee "$out/status"
        failure=1
        continue
    fi
    if [[ "$lane" == piers ]]; then
        piers=${TIREDEYE_PIERS_ROOT:?Set TIREDEYE_PIERS_ROOT to the pinned Piers bundle root}
        if ! printf '%s  %s\n' b0c0287f2dc9bc483c2029f6c5676d251f7958d15b4157ffd347ada2aea45f7a \
            "$piers/app-current/files/lib/kodi/kodi.bin" | sha256sum -c > "$out/piers-check"; then
            printf 'BLOCKED pinned Piers RC2 unavailable\n' | tee "$out/status"
            failure=1
            continue
        fi
        mounts+=(--mount "type=bind,source=$piers/app-current/files,target=/app,readonly"
                 --mount "type=bind,source=$piers/platform/files,target=/opt/fdo,readonly"
                 --mount "type=bind,source=$piers/gl/files,target=/opt/mesa,readonly")
    fi
    if timeout 540 docker run --rm --init --pull=never --network none --cap-drop ALL \
        --security-opt no-new-privileges --memory 2g --cpus 2 --pids-limit 256 --shm-size 256m \
        --user "$(id -u):$(id -g)" \
        --mount "type=bind,source=$root/fixture,target=/fixture,readonly" \
        --mount "type=bind,source=$reference,target=/harness,readonly" \
        --mount "type=bind,source=$out,target=/scratch" \
        --mount "type=bind,source=$candidate,target=/packages/$archive,readonly" \
        "${mounts[@]}" -e "LANE=$lane" -e "DBVER=$db" -e "PHASE=$phase" -e "VERSION=$version" \
        --entrypoint /bin/bash "$image" /fixture/in-container.sh 2>&1 | tee "$out/result.log"; then
        printf 'PASS\n' | tee "$out/status"
    else
        if [[ -f "$out/startup-failure" ]]; then
            printf 'STARTUP_FAILED (%s)\n' "$(cat "$out/startup-failure")" | tee "$out/status"
        else
            printf 'FAILED (see result and Kodi logs)\n' | tee "$out/status"
        fi
        failure=1
    fi
done
exit "$failure"
