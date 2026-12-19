import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import glb from '../dist/knight.web.glb'
const $ = (tag, cls, text, to) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; to?.append(e); return e }
const r = new THREE.WebGLRenderer({ antialias: true })
r.setPixelRatio(Math.min(devicePixelRatio, 2)); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap
r.toneMapping = THREE.NeutralToneMapping; document.body.append(r.domElement)
const scene = new THREE.Scene(); scene.background = new THREE.Color('#dfe2e7')
const cam = new THREE.PerspectiveCamera(28, 1, .05, 40); cam.position.set(-2.2, 1.5, 3.9)
const ctl = new OrbitControls(cam, r.domElement); ctl.target.set(0, .93, 0); ctl.enableDamping = true; ctl.minDistance = .7; ctl.maxDistance = 7; ctl.maxPolarAngle = 1.6; ctl.enablePan = false
// soft boxes the steel reflects
const env = new THREE.Scene(); env.background = new THREE.Color(.36, .38, .42)
const box = (x, y, z, w, h, c) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c, c, c), side: 2 })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m) }
box(-6, 5, 5, 5, 5, 5); box(7, 3, 4, 2, 6, 2.4); box(0, 9, 0, 8, 6, 2.4); box(0, -5, 0, 14, 14, .7); box(-3.5, 0, 8, 1.6, 8, .02); box(3.5, 0, 8, 1.2, 8, .02); box(-8, 1, -2, 1.4, 9, .02); box(5, 2, -7, 3, 7, 2.2); box(-3, 2, -8, 4, 6, 1.2)
scene.environment = new THREE.PMREMGenerator(r).fromScene(env, .012).texture; scene.environmentIntensity = 1.08
const sun = new THREE.DirectionalLight('#fff6ea', 1.15); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048)
Object.assign(sun.shadow.camera, { left: -1.5, right: 1.5, top: 1.5, bottom: -1.5, near: .1, far: 9 }); sun.shadow.radius = 7; sun.shadow.bias = -.0004; sun.shadow.normalBias = .006; scene.add(sun, sun.target)
const floor = new THREE.Mesh(new THREE.CircleGeometry(14, 64), new THREE.ShadowMaterial({ opacity: .2 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor)

// ---- the character: one skeleton, every layer its own object
const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '')
const pair = n => [`plate_${n}_r`, `plate_${n}_l`]
const ROWS = { Clothes: [['Trousers', ['trousers']], ['Boots', ['boots']], ['Padded jacket', ['jacket']], ['Belt', ['belt']]], Mail: [['Shirt', ['mail']], ['Hood', ['hood']]],
  Armor: [['Helmet', ['helmet']], ['Chest', ['plate_chest']], ['Waist', ['plate_waist']], ['Shoulders', pair('shoulder')], ['Upper arms', pair('upperarm')], ['Elbows', pair('elbow')], ['Forearms', pair('forearm')], ['Gauntlets', pair('gauntlet')], ['Thighs', pair('thigh')], ['Knees', pair('knee')], ['Greaves', pair('greave')], ['Shoes', pair('shoe')]] }
const side = n => [`${n}_r`, `${n}_l`]
Object.assign(ROWS, { 'Japanese clothes': [['Kosode', ['kosode']], ['Hakama', ['hakama']], ['Tabi', ['tabi']], ['Obi', ['obi']], ['Swords at the hip', ['daisho']]],
  'Samurai armor': [['Kabuto', ['kabuto']], ['Menpo', ['menpo']], ['Do', ['do']], ['Kusazuri', ['kusazuri']], ['Sode', side('sode')], ['Kote', side('kote')], ['Haidate', side('haidate')], ['Suneate', side('suneate')]] })
const JSOFT = ROWS['Japanese clothes'].flatMap(x => x[1]), SAMURAI = [...JSOFT, ...ROWS['Samurai armor'].flatMap(x => x[1])], KNIGHT = ['Clothes', 'Mail', 'Armor'].flatMap(h => ROWS[h].flatMap(x => x[1]))
const ARMS = { weapon_sword: 'Longsword', weapon_axe: 'Battle axe', weapon_mace: 'Mace', weapon_halberd: 'Halberd', weapon_katana: 'Katana', shield: 'Shield' }
const PIECES = new Set(Object.values(ROWS).flat().flatMap(x => x[1])), SOFT = ['trousers', 'boots', 'jacket', 'belt'], MAIL = [...SOFT, 'mail', 'hood']
const worn = new Set([...KNIGHT, 'weapon_sword', 'shield']), parts = [], mats = {}
gltf.scene.traverse(o => {
  if (!o.isMesh) return
  let p = o; while (p && p.name !== 'body' && !PIECES.has(p.name) && !ARMS[p.name]) p = p.parent
  const [base, ...under] = o.material.name.split('__'); o.castShadow = o.receiveShadow = true; o.frustumCulled = false
  for (const t of [o.material.map, o.material.normalMap, o.material.roughnessMap]) if (t) t.anisotropy = 8
  ;(mats[base] ??= new Set()).add(o.material); parts.push({ mesh: o, piece: p.name, under })
})
scene.add(gltf.scene)
// the hiding rule, the only logic a game needs: material "body__jacket__mail" is not drawn while the jacket or the mail is worn
const dress = () => { for (const p of parts) p.mesh.visible = (p.piece === 'body' || worn.has(p.piece)) && !p.under.some(u => worn.has(u)); for (const { b, ks } of rows) b.setAttribute('aria-pressed', ks.some(k => worn.has(k))) }
const toggle = (...ks) => { const on = ks.some(k => worn.has(k)); for (const k of ks) on ? worn.delete(k) : worn.add(k); dress() }
// one weapon in the right hand at a time; the halberd needs both hands, so the shield goes
const hold = (k, on = !worn.has(k)) => {
  if (!on) worn.delete(k); else { for (const a in ARMS) if (k === 'weapon_halberd' || a === 'weapon_halberd' || (k !== 'shield' && a !== 'shield')) worn.delete(a); worn.add(k) }
  dress(); play(move)
}
const wear = list => { for (const k of PIECES) worn.delete(k); for (const k of list) worn.add(k); dress() }

// ---- panel
const ui = $('div', 'ui', '', document.body), rows = []
const group = name => { $('h2', '', name, ui); return $('div', 'row', '', ui) }
const button = (to, text, fn) => { const b = $('button', '', text, to); b.onclick = fn; return b }
// the panel shows one set at a time; moves are shared
const only = (set, ...els) => { for (const e of els) e.dataset.set = set }
const useSet = s => { document.body.dataset.set = s; for (const k in sets) sets[k].setAttribute('aria-pressed', k === s); wear(s === 's' ? SAMURAI : KNIGHT); hold('shield', false); hold(s === 's' ? 'weapon_katana' : 'weapon_sword', true); if (!MOVES.Move.includes(move) && !MOVES.Fight.includes(move)) play('Guard') }
let g = group('Set'); const sets = { k: button(g, 'Knight', () => useSet('k')), s: button(g, 'Samurai', () => useSet('s')) }
g = group('Outfit'); for (const [n, l, set] of [['Full armor', KNIGHT, 'k'], ['Mail', MAIL, 'k'], ['Plain', SOFT, 'k'], ['Full armor', SAMURAI, 's'], ['Kimono', JSOFT, 's'], ['None', []]]) { const b = button(g, n, () => wear(l)); if (set) only(set, b) }
for (const h in ROWS) { g = group(h); only(h.startsWith('Japanese') || h.startsWith('Samurai') ? 's' : 'k', g, g.previousSibling); for (const [n, ks] of ROWS[h]) rows.push({ ks, b: button(g, n, () => toggle(...ks)) }) }
g = group('Weapons'); for (const k in ARMS) rows.push({ ks: [k], b: button(g, ARMS[k], () => { hold(k); const two = worn.has('weapon_halberd'); if (two !== TWO.includes(move)) play(two ? 'Halberd guard' : 'Guard') }) })
const swatches = (name, list, use) => { const g = group(name); only(/Lacing|Kosode/.test(name) ? 's' : 'k', g, g.previousSibling); const bs = list.map(([label, c, ...v]) => { const b = button(g, '', () => { use(c, ...v); bs.forEach(x => x.setAttribute('aria-pressed', x === b)) }); b.className = 'swatch'; b.style.setProperty('--c', c); b.title = b.ariaLabel = label; return b }); bs[0].setAttribute('aria-pressed', true) }
swatches('Lacing color', [['Red', '#9c1e1a'], ['Indigo', '#22366e'], ['Green', '#2f5a34'], ['White', '#d9d5c8'], ['Orange', '#c8560f']], c => { for (const m of mats.lace) m.color.set(c) })
swatches('Kosode color', [['Indigo', '#1e2848'], ['Black', '#1c1c1f'], ['Crimson', '#6e1418'], ['Sand', '#b9a47c'], ['Moss', '#3d4a2c']], c => { for (const m of mats.silk) m.color.set(c) })
swatches('Jacket color', [['Orange', '#ce460e'], ['Blue', '#274c77'], ['Green', '#48603a'], ['Linen', '#d8cba8'], ['Black', '#2c2a2b']], c => { for (const m of mats.linen) m.color.set(c); for (const m of mats.binding) m.color.set(c).multiplyScalar(.45) })
const rough = new Map([...mats.steel].map(m => [m, m.roughness]))
swatches('Armor color', [['Polished steel', '#d4d7dd', 1], ['Blackened steel', '#5c5f67', 1.5], ['Blued steel', '#4a6285', 1], ['Bronze', '#c98d55', 1.2]], (c, k) => { for (const m of mats.steel) { m.color.set(c); m.roughness = rough.get(m) * k } })
const mixer = new THREE.AnimationMixer(gltf.scene), moves = {}; let now
const TWO = ['Halberd guard', 'Halberd walk', 'Thrust', 'Cleave'], MOVES = { Move: ['Idle', 'Walk', 'Run', 'Crouch', 'Roll', 'Punch', 'Dance'], Fight: ['Guard', 'Strike', 'Combo', 'Heavy', 'Lunge', 'Block', 'Chop'], 'Shield moves': ['Shield guard', 'Bash', 'Charge'], 'Halberd moves': TWO, 'Katana moves': ['Katana guard', 'Katana overhead cut', 'Katana diagonal cut', 'Katana thrust'] }
let move
// with the shield on, the version of the move made for the shield arm plays
const play = n => {
  const clip = gltf.animations.find(c => worn.has('shield') && c.name === `${n} shield`) ?? gltf.animations.find(c => c.name === n), a = mixer.clipAction(clip), same = n === move; move = n
  for (const k in moves) moves[k].setAttribute('aria-pressed', k === n)
  if (a === now) return
  const t = now?.time; a.reset(); if (same) a.time = t; a.play(); if (now) a.crossFadeFrom(now, .25); now = a
}
for (const h in MOVES) {
  g = group(h); if (h.endsWith(' moves')) only(h === 'Katana moves' ? 's' : 'k', g, g.previousSibling); for (const n of MOVES[h]) moves[n] = button(g, n.replace(/^(Shield|Halberd|Katana) /, '').replace(/^./, c => c.toUpperCase()), () => {      // a move brings the weapon it needs
    if (h === 'Katana moves') hold('weapon_katana', true); else if (TWO.includes(n)) hold('weapon_halberd', true); else if (h !== 'Move') { if (!['weapon_sword', 'weapon_axe', 'weapon_mace', 'weapon_katana'].some(k => worn.has(k))) hold(document.body.dataset.set === 's' ? 'weapon_katana' : 'weapon_sword', true); if (h === 'Shield moves') hold('shield', true) } else hold('weapon_halberd', false)
    play(n)
  })
}
g = group('Speed'); const speed = $('input', '', '', g); Object.assign(speed, { type: 'range', min: 0, max: 1.5, step: .05, value: 1, ariaLabel: 'Speed' }); speed.oninput = () => { mixer.timeScale = +speed.value }
for (const h of [...ui.querySelectorAll('h2')]) if (ROWS[h.textContent] || h.textContent.endsWith('color')) ui.append(h, h.nextSibling)      // weapons and moves first
for (const { ks, b } of rows) if (ARMS[ks[0]]) only(ks[0] === 'weapon_katana' ? 's' : 'k', b)
document.body.dataset.set = 'k'; sets.k.setAttribute('aria-pressed', true); dress(); play('Idle')

// ---- click a piece on the figure to take it off
const ray = new THREE.Raycaster(); let down
r.domElement.onpointerdown = e => { down = [e.clientX, e.clientY] }
r.domElement.onpointerup = e => {
  if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return
  ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), cam)
  const on = parts.filter(p => p.mesh.visible); for (const p of on) { p.mesh.computeBoundingSphere(); p.mesh.computeBoundingBox() }
  const h = ray.intersectObjects(on.map(p => p.mesh), false)[0], p = h && on.find(p => p.mesh === h.object); if (p && p.piece !== 'body') ARMS[p.piece] ? hold(p.piece) : toggle(p.piece)
}
const size = () => { const wide = innerWidth > 760, x = wide ? ui.offsetWidth + 20 : 0, w = innerWidth - x, h = innerHeight - (wide ? 0 : ui.offsetHeight); r.setSize(innerWidth, innerHeight); cam.aspect = w / h; cam.setViewOffset(w, h, -x, 0, innerWidth, innerHeight); cam.updateProjectionMatrix() }      // the figure sits in the space the panel leaves free
addEventListener('resize', size); size()
const clock = new THREE.Timer(), hips = gltf.scene.getObjectByName('pelvis'), at = new THREE.Vector3(), step = new THREE.Vector3()
r.setAnimationLoop(t => {
  clock.update(t); const dt = Math.min(clock.getDelta(), .05); mixer.update(dt)
  hips.getWorldPosition(at); step.set(at.x, .93, at.z).sub(ctl.target).multiplyScalar(1 - Math.exp(-3 * dt)); ctl.target.add(step); cam.position.add(step)     // the view follows the hips
  sun.target.position.set(at.x, .9, at.z); sun.position.set(at.x - 2.1, 4.2, at.z + 2.7); ctl.update(dt); r.render(scene, cam)
})
window.knight = { wear, hold, mixer, play, toggle, worn, parts, info: r.info, cam, ctl, get now() { return now } }
