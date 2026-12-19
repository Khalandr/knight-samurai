# Packs assets/knight.glb and src/ into one page: dist/index.html
cd "$(dirname "$0")"; mkdir -p dist
npx gltf-transform webp assets/knight.glb dist/k.glb --quality 90 2>&1 | grep -i error
npx gltf-transform meshopt dist/k.glb dist/knight.web.glb 2>&1 | grep -i error
npx esbuild src/viewer.js --bundle --minify --format=esm --target=es2022 --loader:.glb=binary --outfile=dist/v.js --log-level=error || exit 1
python3 -c "
js=open('dist/v.js').read().replace('</script','<\\\\/script'); css=open('src/page.css').read()
open('dist/index.html','w').write('<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content=\'width=device-width,initial-scale=1\'><title>Knight</title><style>'+css+'</style><body><script type=module>'+js+'</script></body></html>')"
rm dist/v.js dist/k.glb; ls -lh dist/index.html | awk '{print $5}'
