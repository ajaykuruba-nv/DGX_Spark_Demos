tmux new -s impact_summit_ekacare
cd ~/Desktop/impact_summit_ekacare && docker compose up -d && docker compose logs -f vllm-cxr
cd ~/Desktop/impact_summit_ekacare/mcp_server && ./run_http.sh
ngrok http 8001
tmux attach -t impact_summit_ekacare
docker rm -f vllm-cxr