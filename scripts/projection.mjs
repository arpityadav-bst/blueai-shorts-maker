// Use the same scene transforms as the local Three.js animation. No renderer or browser.
export function projectBounds(THREE,frames,atFrame){
  if(!Number.isInteger(frames)||frames<1) throw Error("Expected a positive frame count")
  const bounds=[], last=new Map(), cube=new THREE.Box3(), v=new THREE.Vector3()
  for(let f=0;f<frames;f++){
    const {camera,targets}=atFrame(f)
    camera.updateProjectionMatrix()
    camera.updateWorldMatrix(true,false)
    const ids=new Set()
    if(!Array.isArray(targets)||!targets.length) throw Error("Missing subjects at frame "+f)
    for(const {id,kind,object,padding=0} of targets){
      if(!id||ids.has(id)||!["text","action","product","face"].includes(kind)||!Number.isFinite(padding)||padding<0)
        throw Error("Invalid target at frame "+f)
      ids.add(id)
      for(let parent=object;parent;parent=parent.parent)
        if(!parent.visible) throw Error("Hidden target "+id+" at frame "+f)
      object.updateWorldMatrix(true,true)
      cube.setFromObject(object)
      if(cube.isEmpty()) throw Error("Empty target "+id)
      let left=1,top=1,right=0,bottom=0
      for(let i=0;i<8;i++){
        v.set((i&1?cube.max:cube.min).x,(i&2?cube.max:cube.min).y,(i&4?cube.max:cube.min).z)
        v.project(camera)
        if(!Number.isFinite(v.x+v.y+v.z)||v.z < -1||v.z>1) throw Error("Clipped target "+id+" at frame "+f)
        const x=(1+v.x)/2,y=(1-v.y)/2
        left=Math.min(left,x-padding/1080)
        top=Math.min(top,y-padding/1920)
        right=Math.max(right,x+padding/1080)
        bottom=Math.max(bottom,y+padding/1920)
      }
      if(left<0||top<0||right>1||bottom>1||right<=left||bottom<=top)
        throw Error("Offscreen target "+id+" at frame "+f)
      const rect=[Math.floor(left*1080)/1080,Math.floor(top*1920)/1920,Math.ceil(right*1080)/1080,Math.ceil(bottom*1920)/1920]
      const prior=last.get(id)
      if(prior&&prior[0]===kind&&prior[2]===f-1&&rect.every((n,i)=>n===prior[i+3])) prior[2]=f
      else{
        const row=[kind,f,f,...rect]
        bounds.push(row)
        last.set(id,row)
      }
    }
  }
  return bounds
}
