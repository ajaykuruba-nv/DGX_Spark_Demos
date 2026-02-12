#!/usr/bin/env bash
# Create a tmux session named "impact_summit_ekacare" with 3 panes (no need to press Ctrl+b ")
# Run: ./tmux_3panes.sh   then attach with: tmux attach -t impact_summit_ekacare

SESSION="impact_summit_ekacare"
tmux has-session -t "$SESSION" 2>/dev/null && tmux kill-session -t "$SESSION"

tmux new-session -d -s "$SESSION" -c "$HOME/Desktop/impact_summit_ekacare"
tmux send-keys -t "$SESSION" 'docker compose up -d; docker compose logs -f vllm-cxr' Enter

tmux split-window -t "$SESSION" -v -c "$HOME/Desktop/impact_summit_ekacare/mcp_server"
tmux send-keys -t "$SESSION" 'fuser -k 8001/tcp 2>/dev/null; sleep 1; ./run_http.sh' Enter

tmux split-window -t "$SESSION" -v
tmux send-keys -t "$SESSION" 'ngrok http 8001' Enter

# Optional: balance panes so they're equal size
tmux select-layout -t "$SESSION" even-vertical

echo "Session '$SESSION' created with 3 panes. Attach with: tmux attach -t $SESSION"
tmux attach -t "$SESSION"
