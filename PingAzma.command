#!/bin/sh
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
    echo "Install Python 3.9 or later, then open PingAzma again."
    exit 1
fi
if [ -f ping.py ]; then
    exec python3 ping.py
fi
exec python3 PingAzma.pyz
