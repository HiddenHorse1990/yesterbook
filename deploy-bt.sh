#!/usr/bin/env bash
# 把站点同步到宝塔 Linux（腾讯云）上的网站根目录。
# 服务器信息不入库：写在同目录的 .deploy.env（已被 .gitignore 忽略），格式见 .deploy.env.example。
# 用法：./deploy-bt.sh            正式同步
#       ./deploy-bt.sh --dry-run  只列出会改动的文件
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -f .deploy.env ]]; then
  echo "缺少 .deploy.env：复制 .deploy.env.example 为 .deploy.env 并填好服务器信息" >&2
  exit 1
fi
# shellcheck disable=SC1091
source .deploy.env
: "${BT_HOST:?.deploy.env 里要填 BT_HOST}"
: "${BT_USER:=root}"
: "${BT_PATH:?.deploy.env 里要填 BT_PATH（网站根目录，如 /www/wwwroot/example.com）}"
: "${BT_PORT:=22}"

if grep -rq '{{' index.html privacy terms support; then
  echo "页面里还有未替换的 {{…}} 占位，先填好再部署" >&2
  exit 1
fi

DRY=()
[[ "${1:-}" == "--dry-run" ]] && DRY=(--dry-run)

# 只同步页面文件；不加 --delete，避免误删宝塔生成的 .user.ini / .well-known（SSL 验证）等。
rsync -avz ${DRY[@]+"${DRY[@]}"} -e "ssh -p ${BT_PORT}" \
  --exclude '.*' \
  index.html privacy terms support \
  "${BT_USER}@${BT_HOST}:${BT_PATH}/"

if [[ ${#DRY[@]} -eq 0 ]]; then
  ssh -p "${BT_PORT}" "${BT_USER}@${BT_HOST}" "chown -R www:www '${BT_PATH}/privacy' '${BT_PATH}/terms' '${BT_PATH}/support' '${BT_PATH}/index.html' && find '${BT_PATH}/privacy' '${BT_PATH}/terms' '${BT_PATH}/support' -type d -exec chmod 755 {} + && find '${BT_PATH}/privacy' '${BT_PATH}/terms' '${BT_PATH}/support' '${BT_PATH}/index.html' -type f -exec chmod 644 {} +"
  echo "已同步到 ${BT_HOST}:${BT_PATH}"
fi
