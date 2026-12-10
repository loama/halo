#!/bin/bash
# All OOD3 writer batches from tasks.txt, at most 2 sessions at once.
cd "$(dirname "$0")"
while IFS='|' read -r name task; do printf '%s\0%s\0' "$name" "$task"; done < tasks.txt | xargs -0 -n 2 -P 2 ./run_writer.sh
