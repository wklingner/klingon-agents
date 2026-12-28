#!/usr/bin/env bash
# Sets up the lab machine to run the agents on its own, without the Mac.
# Run as the lab user (wburkhardt) on the lab machine:
#   curl -fsSL https://raw.githubusercontent.com/wklingner/klingon-agents/main/lab/setup.sh -o ~/setup-agents.sh
#   bash ~/setup-agents.sh
# It changes nothing that already exists, so it is safe to run again.
set -euo pipefail
REPO="$HOME/klingon-agents"

echo "1/5 Claude Code"
if ! command -v claude >/dev/null && [ ! -x "$HOME/.local/bin/claude" ]; then
  curl -fsSL https://claude.ai/install.sh | bash
fi

echo "2/5 Repo (separate from ~/laurie/repo, which gate.sh uses)"
[ -d "$REPO/.git" ] || git clone https://github.com/wklingner/klingon-agents.git "$REPO"

echo "3/5 Torch Python for the smoke tests (the lab's training venv)"
[ -e "$REPO/.venv" ] || ln -s "$HOME/laurie/venv" "$REPO/.venv"
"$REPO/.venv/bin/python3" -c "import torch; print('   torch', torch.__version__)"

echo "4/5 'ssh lab-agents' on this machine, through the same gate.sh"
key="$HOME/.ssh/klingon_agents_local"
[ -f "$key" ] || ssh-keygen -q -t ed25519 -N '' -f "$key" -C klingon-agents-local
touch "$HOME/.ssh/authorized_keys" "$HOME/.ssh/config"
if ! grep -q klingon-agents-local "$HOME/.ssh/authorized_keys"; then
  echo "command=\"$HOME/laurie/gate.sh\",no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-pty $(cat "$key.pub")" >> "$HOME/.ssh/authorized_keys"
fi
if ! grep -q '^Host lab-agents' "$HOME/.ssh/config"; then
  printf '\nHost lab-agents\n  HostName localhost\n  User %s\n  IdentityFile %s\n  IdentitiesOnly yes\n' "$USER" "$key" >> "$HOME/.ssh/config"
fi
chmod 700 "$HOME/.ssh"; chmod 600 "$HOME/.ssh/authorized_keys" "$HOME/.ssh/config"
ssh -o StrictHostKeyChecking=accept-new lab-agents status | tail -n 1

echo "5/5 Background service"
mkdir -p "$HOME/.config/systemd/user"
cp "$REPO/lab/klingon-agents.service" "$HOME/.config/systemd/user/"
systemctl --user daemon-reload

cat <<MSG

Done. Three steps left, by hand:
  a) Log in to Claude:   claude          (then /login, then /exit)
  b) GitHub push access: cd $REPO && git config credential.helper store && git push
                         (username wklingner, password = your fine-grained token)
  c) Start it, and keep it running after you log out:
       sudo loginctl enable-linger $USER
       systemctl --user enable --now klingon-agents
Watch it:  journalctl --user -u klingon-agents -f
Stop it:   systemctl --user stop klingon-agents
MSG
