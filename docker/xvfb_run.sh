#!/bin/bash
# Start a virtual X server (software OpenGL via Mesa llvmpipe) and run the given command.
export DISPLAY=${DISPLAY:-:99}
if ! xdpyinfo >/dev/null 2>&1; then
  Xvfb $DISPLAY -screen 0 1280x1024x24 +extension GLX -nolisten tcp >/tmp/xvfb.log 2>&1 &
  sleep 2
fi
exec "$@"
