import {projectBounds} from "../scripts/projection.mjs"
import * as THREE from "../renderer/node_modules/three/build/three.module.js"
import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
const html=readFileSync(new URL("../platform-ui/calibrate.html",import.meta.url),"utf8")
new Function(html.split("<script>")[1].split("</script>")[0])
const camera=new THREE.PerspectiveCamera(60,9/16,0.1,100)
camera.position.z=5
const object=new THREE.Mesh(new THREE.BoxGeometry(0.25,0.25,0.25))
const frame=()=>({camera,targets:[{kind:"face",id:"nose",object,padding:4}]})
const rows=projectBounds(THREE,4,f=>{object.position.x=f<3?0:1;return frame()})
assert.equal(rows.length,2)
assert.deepEqual(rows[0].slice(0,3),["face",0,2])
assert.ok(rows[1][5]>rows[0][5])
object.position.x=10
assert.throws(()=>projectBounds(THREE,1,frame),/Offscreen/)
object.position.set(0,0,8)
assert.throws(()=>projectBounds(THREE,1,frame),/Clipped/)
object.visible=false
assert.throws(()=>projectBounds(THREE,1,frame),/Hidden/)
console.log("Projection checks and calibration script syntax passed")
