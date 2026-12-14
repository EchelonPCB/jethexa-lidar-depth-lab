#!/bin/zsh
# Get the FULL recording used in the example report (8 runs, about 100 sets each, 83 MB zip) into data/sweep_2026-11-02/.
# The repository only carries every 10th set (data/sample_2026-11-02/) to stay small.
#   zsh get_full_data.sh                       download it from the course repository's release page
#   zsh get_full_data.sh path/to/the_file.zip  use a copy you already have (for example from your instructor)
set -e
cd ${0:A:h}
ZIP_NAME=jethexa_lidar_depth_sweep_2026-11-02_full.zip
SHA256=14a3ec9d931e44229310dabed641286fbeccdd55083140f05dabaa2af3546803
URL=${DATA_URL:-https://github.com/EchelonPCB/jethexa-lidar-depth-lab/releases/download/data-2026-11-02/$ZIP_NAME}

[[ -d data/sweep_2026-11-02 ]] && { echo "Already there: data/sweep_2026-11-02"; exit 0; }
if [[ -n $1 ]]; then
  ZIP=$1
else
  [[ -n $URL ]] || { echo "No download address set yet. Get $ZIP_NAME from your instructor, then:  zsh get_full_data.sh <path to the zip>"; exit 1; }
  ZIP=data/$ZIP_NAME
  echo "== downloading $ZIP_NAME (83 MB)"
  curl -L --fail -o $ZIP "$URL"
fi
echo "== checking the file is complete and unchanged (SHA-256)"
GOT=$( (shasum -a 256 "$ZIP" 2>/dev/null || sha256sum "$ZIP") | awk '{print $1}')
[[ $GOT == $SHA256 ]] || { echo "Checksum does not match (got $GOT). The download is incomplete or a different file."; exit 1; }
echo "== unpacking into data/"
unzip -q "$ZIP" -d data
[[ $ZIP == data/$ZIP_NAME ]] && rm -f "$ZIP"
echo "Done: data/sweep_2026-11-02 ($(ls -d data/sweep_2026-11-02/run_* | wc -l | tr -d ' ') runs). Now:  zsh run_example.sh"
