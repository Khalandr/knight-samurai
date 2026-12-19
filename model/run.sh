# Usage: model/run.sh [noexport]     Blender 5.3 is needed. Set BLENDER=/path/to/blender if it is not found.
cd "$(dirname "$0")/.."; B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"; [ -x "$B" ] || B="$(command -v blender)"
[ -x "$B" ] || { echo "Blender not found. Set BLENDER=/path/to/blender"; exit 1; }
"$B" --background --python model/build.py -- "$@" 2>&1 | grep -E '^(TRIS|CLIP|DONE|NOTE|SOLID|POKE)|Error|line |Traceback'
