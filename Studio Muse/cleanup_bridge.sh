#!/bin/bash
echo "🧹 Force cleaning ALL Muse Bridge processes..."
pkill -9 -f muse_bridge.py
if [ -f "muse_bridge.lock" ]; then
    rm muse_bridge.lock
    echo "🔓 Lock file forced removed."
fi
echo "✅ Nuked from orbit. You can restart now."
