#!/bin/zsh
cd "$(dirname "$0")/web" || exit 1
echo "正在啟動 AI 隱私與訓練條款雷達 · PrivacyRadar (http://127.0.0.1:4182)..."
(sleep 2 && open "http://127.0.0.1:4182") &
npx vite preview --host 127.0.0.1 --port 4182
