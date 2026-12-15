#!/usr/bin/env bash
set -euo pipefail

source_image=${1:?Source image reference is required}
source_version=${2:?Source version is required}
target_image=${3:?Target image reference is required}
target_version=${4:-}
results="$PWD/lr2-results"
load_pid=

export APP_IMAGE="$source_image"
export EXACTMATCH_TEST_DATABASE="exactmatch_check_${GITHUB_RUN_ID:-$$}"
export POSTGRES_DB="$EXACTMATCH_TEST_DATABASE"
export POSTGRES_PASSWORD=$(openssl rand -hex 24)
export SECRET_KEY=$(openssl rand -hex 32)
export GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 24)
export OPENROUTER_API_KEY=lab-ci-unused

mkdir -p "$results"

finish() {
    local status=$?
    if [[ -n $load_pid ]]; then
        touch "$results/.stop"
        wait "$load_pid" || true
        awk -F '\t' 'NR > 1 { counts[$1 "\t" $2]++ } END { for (key in counts) print key "\t" counts[key] }' \
            "$results/http.tsv" | sort > "$results/http-counts.tsv"
    fi
    docker compose ps --all > "$results/final-compose.txt" 2>&1 || true
    docker compose logs --no-color --timestamps srv-nginx > "$results/nginx.log" 2>&1 || true
    printf 'exit=%s\n' "$status" >> "$results/run.txt"
}
trap finish EXIT

change_phase() {
    printf '%s\n' "$1" > "$results/.phase-next"
    mv "$results/.phase-next" "$results/.phase"
}

load_home() {
    local phase code version curl_exit response
    printf 'phase\thttp\tversion\tcurl_exit\n'
    while [[ ! -e $results/.stop ]]; do
        phase=$(< "$results/.phase")
        curl_exit=0
        response=$(curl -ksS --connect-timeout 1 --max-time 2 -o /dev/null \
            -w '%{http_code}\t%header{x-app-version}' https://localhost/home) || curl_exit=$?
        IFS=$'\t' read -r code version <<< "$response"
        if (( curl_exit != 0 )); then
            code=000
        fi
        printf '%s\t%s\t%s\t%s\n' "$phase" "$code" "$version" "$curl_exit"
        sleep 0.1
    done
}

capture_state() {
    local stage=$1 expected=$2
    docker compose ps --all > "$results/$stage-compose.txt"
    curl -kfsS --max-time 3 --retry 5 --retry-connrefused --retry-delay 1 \
        -D "$results/$stage-version.headers" https://localhost/version > "$results/$stage-version.json"
    if ! jq -e --arg version "$expected" '.version == $version and (.host | length > 0)' \
        "$results/$stage-version.json" > /dev/null; then
        printf 'Expected version %s during %s. Received: ' "$expected" "$stage" >&2
        cat "$results/$stage-version.json" >&2
        exit 1
    fi
    cat "$results/$stage-version.json"
    curl -kfsS --max-time 3 https://localhost/home > "$results/$stage-home.html"
    grep -Fq "Версия $expected · Реплика" "$results/$stage-home.html"
}

capture_browser() {
    local stage=$1
    timeout 40s google-chrome --headless --no-sandbox --disable-dev-shm-usage \
        --ignore-certificate-errors --enable-logging=stderr --window-size=1440,2100 \
        --user-data-dir="$RUNNER_TEMP/exactmatch-$stage" \
        --screenshot="$results/$stage-home.png" https://localhost/home > "$results/$stage-browser.log" 2>&1
    test -s "$results/$stage-home.png"
}

printf 'runner=%s\nrun_attempt=%s\nsource=%s\nsource_version=%s\ntarget=%s\n' \
    "${RUNNER_NAME:-local}" "${GITHUB_RUN_ATTEMPT:-}" "$source_image" "$source_version" "$target_image" >> "$results/run.txt"
if ! docker pull "$source_image"; then
    printf 'Unable to pull the expected starting image: %s\n' "$source_image" >&2
    exit 1
fi
docker pull "$target_image"
source_id=$(docker image inspect --format '{{.Id}}' "$source_image")
target_id=$(docker image inspect --format '{{.Id}}' "$target_image")
if [[ $source_id == "$target_id" ]]; then
    printf 'Source and target point to the same image: %s\n' "$source_id" >&2
    exit 1
fi
if [[ -z $target_version ]]; then
    image_environment=$(docker image inspect --format '{{range .Config.Env}}{{println .}}{{end}}' "$target_id")
    target_version=$(sed -n 's/^APP_VERSION=//p' <<< "$image_environment")
fi
[[ -n $target_version ]] || { echo 'APP_VERSION is missing from the target image.' >&2; exit 1; }
printf 'source_id=%s\ntarget_id=%s\ntarget_version=%s\n' "$source_id" "$target_id" "$target_version" >> "$results/run.txt"

./deploy.sh 2>&1 | tee "$results/bootstrap.log"
capture_state before "$source_version"
capture_browser before

change_phase before
load_home > "$results/http.tsv" 2> "$results/curl-errors.log" &
load_pid=$!
sleep 5
change_phase update
deploy_status=0
APP_IMAGE="$target_image" ./deploy.sh 2>&1 | tee "$results/deploy.log" || deploy_status=$?
change_phase after
sleep 5
touch "$results/.stop"
(( deploy_status == 0 )) || exit "$deploy_status"

capture_state after "$target_version"
capture_browser after
