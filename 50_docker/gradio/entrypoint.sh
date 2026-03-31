#!/bin/bash
# Créer un symlink vers le binaire claude le plus récent
if [ -d /host-claude/versions ]; then
    CLAUDE_BIN=$(ls -t /host-claude/versions/ | head -1)
    if [ -n "$CLAUDE_BIN" ]; then
        ln -sf "/host-claude/versions/$CLAUDE_BIN" /usr/local/bin/claude
        chmod +x /usr/local/bin/claude
        echo "Claude CLI linked: /host-claude/versions/$CLAUDE_BIN"
    fi
fi

exec "$@"
