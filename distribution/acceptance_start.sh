# Sourced only after the independent inventory outside this directory passes.
# Deployment substitutes the absolute control directory, digests and optional 3.11 flag.
if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    printf 'STOP. Start from step 0 in the current acceptance guide.\n' >&2
    exit 2
fi
unset -f incfinder_gate incfinder_accept 2>/dev/null || return 2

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

incfinder_accept() {
    local log rc reply
    local action=${1:-}
    if [[ $action != native ]]; then
        case " $* " in
            *" -h "*|*" --h "*|*" --help "*) action=--help ;;
        esac
    fi
    case "$action" in
        -h|--h|--help)
            printf '%s\n' 'incfinder_accept ACTION [script|native]' \
                'setup      使用已核缓存安装，已有环境通过检查后复用' \
                'activate   在本终端激活并核对程序来源' \
                'check      检查模型和程序' \
                'example    运行或核对官方示例' \
                'inputs     准备练习输入' \
                'predict    运行脚本练习，遇到已有结果时按菜单操作' \
                'native     在已核验环境调用 incfinder，例如 incfinder_accept native predict --help' \
                'view / trace / receipt / conflict / recover  另加 script 或 native' \
                'info       核对并显示本次验收身份' \
                'identity   输出安装记录' \
                '示例  incfinder_accept view script'
            return 0
            ;;
    esac
    case "${1:-}" in
        info|setup|activate)
            if (( $# != 1 )); then
                printf '此步骤不需要附加参数。请使用 incfinder_accept --help。\n' >&2
                return 2
            fi
            ;;
    esac
    case "${1:-}" in
        info)
            if [[ ${CONDA_PREFIX:-} == '@ROOT@/env' ]]; then
                incfinder_gate 0B
            else
                incfinder_gate 0A
            fi
            ;;
        setup)
            incfinder_gate 0A quiet || return 2
            log=$(/usr/bin/mktemp '@CONTROL@/setup.XXXXXXXX') || return 2
            printf '正在检查安装文件和环境，请等待…\n'
            if bash release/incfinder-@VERSION@/tutorial.sh setup --reuse @OPT@ >"$log"; then
                incfinder_gate 0A quiet || return 2
                if /usr/bin/grep -q '^Reused verified env/' "$log"; then
                    printf '已核实已有安装。\n'
                elif /usr/bin/grep -q '^Ready: env/' "$log"; then
                    printf '安装完成。\n'
                else
                    /usr/bin/cat "$log" >&2
                    printf 'STOP. 未发现安装完成提示。请保留记录 %s\n' "$log" >&2
                    return 2
                fi
                printf '下一步  incfinder_accept activate\n'
            else
                rc=$?
                /usr/bin/cat "$log" >&2
                printf 'STOP. 安装未完成。保留目录及记录 %s\n' "$log" >&2
                return "$rc"
            fi
            ;;
        activate)
            incfinder_gate 0A quiet || return 2
            source ./tutorial.sh || return 2
            incfinder_gate 0B active
            ;;
        native)
            shift
            incfinder_gate 0B quiet >&2 || return 2
            command incfinder "$@"
            ;;
        inputs|view|trace|recover)
            incfinder_gate 0B quiet || return 2
            if reply=$(bash ./tutorial.sh "$@"); then
                case "$1" in
                    inputs)
                        printf '%s\n' "$reply" | /usr/bin/sed -E 's/ [0-9a-f]{64}$//'
                        ;;
                    *) printf '%s\n' "$reply" | /usr/bin/awk '
                        /^(same_build|same_format|history): / { print }
                        /^Run [0-9a-f-]+$/ { show = 1 }
                        show && !/^Manifest SHA-256 / && !/^\$ incfinder / { print }
                        END { if (!show) exit 2 }' || {
                            printf '%s\n' "$reply" >&2
                            printf 'STOP. 未能识别运行记录。请保留上述输出。\n' >&2
                            return 2
                        }
                        ;;
                esac
            else
                rc=$?
                printf '%s\n' "$reply" >&2
                return "$rc"
            fi
            ;;
        check|example|predict|receipt|conflict|identity)
            incfinder_gate 0B quiet || return 2
            bash ./tutorial.sh "$@"
            ;;
        *)
            printf '请按当前指南选择操作。查看完整身份请运行 incfinder_accept info。\n' >&2
            return 2
            ;;
    esac
}

# A new base login may enter the assigned workspace. Never silently switch
# between historical workspaces or reinterpret a stale activation as current.
if [[ $PWD == "$HOME" || $PWD == '@ROOT@' ]]; then
    builtin cd -P -- '@ROOT@' || {
        printf 'STOP. 预期目录 @ROOT@ 无法进入。实际目录 %s。请保留提示并重新连接。\n' "$PWD" >&2
        unset -f incfinder_gate incfinder_accept
        return 2
    }
fi
incfinder_gate 0A start || {
    unset -f incfinder_gate incfinder_accept
    return 2
}
