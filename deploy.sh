#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

: "${APP_IMAGE:?Укажите скачанный или собранный образ в APP_IMAGE}"
export APP_IMAGE
wait_timeout=${DEPLOY_TIMEOUT:-120}
replica_count=3

fail() {
    printf '%s\n' "$*" >&2
    exit 1
}

[[ $wait_timeout =~ ^[1-9][0-9]{0,8}$ ]] || fail 'DEPLOY_TIMEOUT должен быть целым числом секунд больше нуля'
exec 9<.
flock -n 9 || fail 'Из этой копии проекта уже выполняется выкладка'

list_replicas() {
    local ids
    ids=$(docker compose ps --all -q srv-app) || return
    replicas=()
    if [[ -n $ids ]]; then
        mapfile -t replicas <<< "$ids"
    fi
}

find_new_replicas() {
    list_replicas || return
    new_replicas=()
    local id
    for id in "${replicas[@]}"; do
        if [[ ! ${previous_ids[$id]+present} ]]; then
            new_replicas+=("$id")
        fi
    done
}

clean_failed_attempt() {
    local status=$?
    if (( status != 0 )); then
        if ! find_new_replicas; then
            printf 'Не удалось получить список реплик для очистки\n' >&2
        elif (( ${#new_replicas[@]} > 0 )); then
            printf 'Удаляем реплики этой попытки\n' >&2
            docker rm -f "${new_replicas[@]}" >&2 || printf 'Не удалось удалить все новые реплики\n' >&2
        fi
    fi
}

wait_for_replicas() {
    local deadline=$((SECONDS + wait_timeout))
    local id image state health ready
    while true; do
        ready=0
        for id in "$@"; do
            read -r image state health <<< "$(docker inspect --format '{{.Image}} {{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$id")"
            [[ $image == "$image_id" ]] || fail "Реплика $id использует образ $image, ожидался $image_id"
            case "$state/$health" in
                running/healthy) ready=$((ready + 1)) ;;
                running/starting|restarting/*) ;;
                *) fail "Реплика $id в состоянии $state/$health" ;;
            esac
        done
        if (( ready == $# )); then
            return
        fi
        (( SECONDS < deadline )) || fail "За $wait_timeout с готовы $ready из $# реплик"
        sleep 1
    done
}

check_versions() {
    local id
    for id in "$@"; do
        docker exec "$id" python -c '
import json
import os
import socket
from urllib.request import urlopen

version = os.environ["APP_VERSION"]
host = socket.gethostname()
with urlopen("http://127.0.0.1:8000/version", timeout=3) as response:
    actual = json.load(response)
if actual != {"version": version, "host": host}:
    raise SystemExit(f"Unexpected /version response: {actual}")
print(f"{host} {version}")
'
    done
}

image_id=$(docker image inspect --format '{{.Id}}' "$APP_IMAGE")
printf 'Выкладка %s (%s)\n' "$APP_IMAGE" "$image_id"
list_replicas
declare -A previous_ids=()
target_replicas=()
old_replicas=()
for id in "${replicas[@]}"; do
    previous_ids[$id]=1
    if [[ $(docker inspect --format '{{.Image}}' "$id") == "$image_id" ]]; then
        target_replicas+=("$id")
    else
        old_replicas+=("$id")
    fi
done

if (( ${#target_replicas[@]} != replica_count )); then
    before=("${replicas[@]}")
    for id in "${before[@]}"; do
        [[ $(docker inspect --format '{{.State.Running}}' "$id") == true ]] ||
            fail "Существующая реплика $id остановлена. Проверьте docker compose ps --all srv-app"
    done
    if (( ${#before[@]} == 0 )); then
        docker compose up -d --wait --wait-timeout "$wait_timeout" --no-recreate srv-db
    fi

    trap clean_failed_attempt EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    docker compose up -d --no-deps --no-recreate --no-build --pull never \
        --scale "srv-app=$((${#before[@]} + replica_count))" srv-app
    find_new_replicas
    (( ${#new_replicas[@]} == replica_count )) ||
        fail "Создано ${#new_replicas[@]} реплик, ожидалось $replica_count"
    target_replicas=("${new_replicas[@]}")
    old_replicas=("${before[@]}")
fi

wait_for_replicas "${target_replicas[@]}"
check_versions "${target_replicas[@]}"

nginx=$(docker compose ps -q srv-nginx)
if [[ -z $nginx ]]; then
    docker compose up -d --wait --wait-timeout "$wait_timeout" --no-deps --no-recreate srv-nginx
fi

# Сохраняем проверенные реплики, если остановка старой версии прервётся.
trap - EXIT
for index in "${!old_replicas[@]}"; do
    id=${old_replicas[$index]}
    docker stop "$id"
    docker rm "$id"
    if (( index + 1 < ${#old_replicas[@]} )); then
        # Даём nginx время обновить список адресов (resolver valid=2s).
        sleep 2
    fi
done

list_replicas
(( ${#replicas[@]} == replica_count )) ||
    fail "Ожидалось $replica_count реплики, осталось ${#replicas[@]}"
wait_for_replicas "${replicas[@]}"
printf 'Итоговые реплики и версии:\n'
check_versions "${replicas[@]}"
printf 'Выкладка завершена\n'
