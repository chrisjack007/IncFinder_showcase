# Sourced only after the independent inventory outside this directory passes.
# Deployment substitutes the absolute control directory, digests and optional 3.11 flag.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    printf 'STOP. Start from step 0 in the current acceptance guide.\n' >&2
    exit 2
fi
unset -f incfinder_gate 2>/dev/null || return 2

incfinder_gate() {
    local entry python_path control='@CONTROL@'
    printf '%s  %s\n' '@GUARD@' "$control/acceptance_guard.py" |
        /usr/bin/sha256sum --check --quiet - || {
        printf 'STOP. 校验程序缺失或已变化。应使用本轮独立校验程序。请保留提示并重新打开当前指南。\n' >&2
        return 2
    }
    entry=$(command -v incfinder || true)
    python_path=$(command -v python || true)
    /usr/bin/python3 -I -B "$control/acceptance_guard.py" "$control/current.json" \
        '@TARGET@' "$1" "$entry" "$python_path" "${2:-details}"
}

# A new base login may enter the assigned workspace. Never silently switch
# between historical workspaces or reinterpret a stale activation as current.
if [[ $PWD == "$HOME" || $PWD == '@ROOT@' ]]; then
    builtin cd -P -- '@ROOT@' || {
        printf 'STOP. 预期目录 @ROOT@ 无法进入。实际目录 %s。请保留提示并重新连接。\n' "$PWD" >&2
        unset -f incfinder_gate
        return 2
    }
fi
incfinder_gate 0A start || {
    unset -f incfinder_gate
    return 2
}
