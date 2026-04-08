#!/usr/bin/env bash
set -euo pipefail

WORKSPACE_DIR="${WORKSPACE_DIR:-$(pwd)}"
cd "$WORKSPACE_DIR"

mkdir -p .runtime monitors/state

python3 twitter_multi_monitor.py > .runtime/twitter_monitor_latest.txt

if grep -qx 'NO_REPLY' .runtime/twitter_monitor_latest.txt; then
  exit 0
fi

python3 - <<'PY'
from pathlib import Path
text = Path('.runtime/twitter_monitor_latest.txt').read_text(encoding='utf-8')
items = [x.strip() for x in text.split('\n---\n') if x.strip() and x.strip() != 'NO_REPLY']
for i, item in enumerate(items, 1):
    Path(f'.runtime/twitter_push_{i}.txt').write_text(item + '\n', encoding='utf-8')
print(len(items))
PY

# 在这里接入另一个机器人自己的发送逻辑
# 例如读取 .runtime/twitter_push_*.txt 然后发送到 Telegram / Feishu / 企业微信等
