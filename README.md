# Twitter Material Monitor

用于监控 X/Twitter 数码账号，采集带图帖子，输出为“中文正文 + 全图片链接”的素材格式。

## 包含内容
- accounts.json：监控账号池
- .env.example：环境变量模板
- twitter_multi_monitor.py：主监控脚本
- run_twitter_push.sh：执行脚本
- twitter-push.service：systemd service
- twitter-push.timer：systemd timer

## 快速安装
```bash
mkdir -p /opt/twitter-monitor/monitors/state
mkdir -p /opt/twitter-monitor/.runtime
cp -r ./* /opt/twitter-monitor/
cd /opt/twitter-monitor
cp .env.example .env
# 编辑 .env 填入 TWITTERAPI_IO_KEY
chmod +x twitter_multi_monitor.py run_twitter_push.sh
mkdir -p ~/.config/systemd/user
cp twitter-push.service ~/.config/systemd/user/
cp twitter-push.timer ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now twitter-push.timer
```

## 手动测试
```bash
cd /opt/twitter-monitor
export $(grep -v '^#' .env | xargs)
./run_twitter_push.sh
cat .runtime/twitter_monitor_latest.txt
```

## 说明
run_twitter_push.sh 目前只负责采集和拆分消息，不包含具体发送到 Telegram/Feishu/微信群的逻辑。另一个机器人只需在该脚本末尾补自己的发送逻辑即可。
