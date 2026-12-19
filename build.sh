# Packs assets/knight.glb and src/ into one page: dist/index.html   (needs Node only)
cd "$(dirname "$0")"; mkdir -p dist
npx gltf-transform webp assets/knight.glb dist/k.glb --quality 90 2>&1 | grep -i error
npx gltf-transform meshopt dist/k.glb dist/knight.web.glb 2>&1 | grep -i error
npx esbuild src/viewer.js --bundle --minify --format=esm --target=es2022 --loader:.glb=binary --outfile=dist/v.js --log-level=error || exit 1
node -e "
const fs=require('fs'), js=fs.readFileSync('dist/v.js','utf8').split('</script').join('<\\\\/script'), css=fs.readFileSync('src/page.css','utf8')
fs.writeFileSync('dist/index.html','<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\'width=device-width,initial-scale=1\'><title>Knight and samurai</title><style>'+css+'</style><body><script type=module>'+js+'</script></body></html>')
console.log((fs.statSync('dist/index.html').size/1048576).toFixed(0)+'M')"
rm dist/v.js dist/k.glb
