# Usage: model/run.sh [noexport]
cd "$(dirname "$0")/.."; "${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" --background --python model/build.py -- "$@" 2>&1 | grep -E '^(TRIS|CLIP|DONE|NOTE|SOLID|POKE)|Error|line |Traceback'
