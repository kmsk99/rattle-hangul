#!/usr/bin/env bash
# 맥의 소스를 원격 빌드 머신에 맞추고 증분 검사(.dev)를 돌린다. 요약만 출력, 전체 로그는 원격 ~/hangul-dev.log
# 사용: scripts/remote_dev.sh [--only PREFIX]
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
HOST=${RATTLE_REMOTE:?RATTLE_REMOTE 에 x86-64 Linux 빌드 머신의 ssh 호스트를 넣는다}
SSH="ssh -n ${RATTLE_SSH_OPTS:-} $HOST"
rsync -az --delete --exclude ref/ --exclude .git/ -e "ssh ${RATTLE_SSH_OPTS:-}" "$ROOT/" $HOST:rattle-hangul/
ARGS=""; [ $# -gt 0 ] && ARGS="-- $*"
$SSH "cd ~/rattle-hangul && export PATH=\$HOME/.local/bin:\$PATH && bazel run //hangul:hangul.dev $ARGS > ~/hangul-dev.log 2>&1; echo EXIT=\$? >> ~/hangul-dev.log"
$SSH "grep -v '^\[\|^INFO\|^Loading\|^Analyzing\|^Computing\|^ *$\|^Target\|^  bazel-bin' ~/hangul-dev.log" | head -${LINES_MAX:-80}
