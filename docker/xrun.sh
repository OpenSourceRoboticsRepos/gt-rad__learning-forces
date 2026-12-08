#!/bin/bash
# Start a private Xvfb (xvfb-run hangs waiting for SIGUSR1 inside the 16.04 container) and run "$@".
D=:$((90 + RANDOM % 100))
Xvfb $D -screen 0 1920x1080x24 -nolisten tcp >/dev/null 2>&1 &
XPID=$!
for i in $(seq 50); do [ -e /tmp/.X11-unix/X${D#:} ] && break; sleep 0.2; done
DISPLAY=$D "$@"; rc=$?
kill $XPID 2>/dev/null
exit $rc
