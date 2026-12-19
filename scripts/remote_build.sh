#!/usr/bin/env bash
# 맥의 소스를 원격 빌드 머신에 맞추고 전체 검증 빌드(bazel build //hangul:hangul)를 돌린다.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
HOST=${RATTLE_REMOTE:?RATTLE_REMOTE 에 x86-64 Linux 빌드 머신의 ssh 호스트를 넣는다}
SSH="ssh -n ${RATTLE_SSH_OPTS:-} $HOST"
rsync -az --delete --exclude ref/ --exclude .git/ -e "ssh ${RATTLE_SSH_OPTS:-}" "$ROOT/" $HOST:rattle-hangul/
$SSH "cd ~/rattle-hangul && export PATH=\$HOME/.local/bin:\$PATH && bazel build ${*:-//hangul:hangul} > ~/hangul-build.log 2>&1; echo EXIT=\$?; grep -E '^error|^    goal|^warning|axiom' ~/hangul-build.log | cut -c1-220 | head -30"
