#!/bin/bash
# Keep the sign-in of the sandboxed Gemini tool: copy the token file when it changes, and put the
# copy back when the file is gone (an agy outside the sandbox deletes it when it renews its own
# token). The copy stays in the same folder with the same rights. Writes what it did to a log.
T=$HOME/.gemini/antigravity-cli/antigravity-oauth-token-unified
C=$HOME/.gemini/antigravity-cli/.antigravity-oauth-token-unified.kept
L=/home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/runs/token_guard.log
umask 077
while true; do
  if [ -s "$T" ]; then
    if ! cmp -s "$T" "$C" 2>/dev/null; then cp -p "$T" "$C.tmp" && mv "$C.tmp" "$C" && echo "$(date +%F_%T) copied" >> $L; fi
  elif [ -s "$C" ]; then
    cp -p "$C" "$T.tmp" && mv "$T.tmp" "$T" && echo "$(date +%F_%T) RESTORED" >> $L
  fi
  sleep 2
done
