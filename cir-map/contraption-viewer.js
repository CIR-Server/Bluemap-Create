
// BlueMap 5.7. Called after its opaque/cutout mesh pass, while the camera still has tile offsets.
// Assemblies share the live depth buffer and the map's materials. No separate canvas or live endpoint.
const cirDrawContraptions = (() => {
  const models = /*CIR_ASSEMBLIES*/[];
  const states = new WeakMap();
  const bounds = new BoxGeometry(1,1,1);
  const testMaterial = new MeshBasicMaterial({colorWrite:false, depthWrite:false, depthTest:true, side:2});
  function drop(cache, gl) {
    cache.dead = true;
    if (cache.query && !gl.isContextLost()) gl.deleteQuery(cache.query);
    if (cache.group) for (const m of cache.group.children) m.geometry.dispose();
  }
  async function loadGeometry(c, d, materials) {
    const group = new Group$1();
    try {
      for (const [dx,dy,dz,encoded] of d.mesh) {
        const bytes=Uint8Array.from(atob(encoded), v=>v.charCodeAt(0));
        const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
        const data=await new Response(stream).arrayBuffer();
        if (c.dead) return;
        const geo=new PRBMLoader().parse(data);
        // Preserve the signed byte normals. Translation belongs to the mesh, not the vertices.
        const piece=new Mesh(geo,materials);
        piece.position.set(dx,dy,dz);
        group.add(piece);
      }
      const box=new Box3().setFromObject(group);
      const test=new Mesh(bounds,testMaterial);
      box.getCenter(test.position);
      box.getSize(test.scale).addScalar(.02);
      c.probe=new Group$1();
      c.probe.add(test);
      c.scene=new Scene();
      c.scene.add(group,c.probe);
      c.group=group;
      c.loaded=true;
    } finally {
      if (!c.loaded) for (const m of group.children) m.geometry.dispose();
    }
  }
  return function draw(v, ox, oz) {
    let state=states.get(v);
    if (state?.failed || document.hidden) return;
    const gl=v.renderer.getContext();
    if (gl.isContextLost()) return;
    try {
      const mat=v.map.hiresMaterial, map=v.map.data.id;
      if (!state || state.mat!==mat) {
        if (state) for (const c of state.cache.values()) drop(c,gl);
        state={mat,cache:new Map(),list:models.filter(m=>m.map===map)};
        states.set(v,state);
      }
      if (!state.list.length) return;
      const now=performance.now();
      const tm=v.map.hiresTileManager,tiles=tm.scene.children;
      const {tileSize, translate}=v.map.data.hires;
      for (const d of state.list) {
        let c=state.cache.get(d);
        const [x,y,z]=d.pivot;
        const tx=x-((x-translate.x)%tileSize.x+tileSize.x)%tileSize.x;
        const tz=z-((z-translate.z)%tileSize.z+tileSize.z)%tileSize.z;
        if (v.controlsManager.distance>200 || !tiles.some(m=>m.visible && m.position.x===tx && m.position.z===tz)) {
          if (c) { drop(c,gl); state.cache.delete(d); }
          continue;
        }
        if (!c) {
          c={visible:!gl.createQuery,next:0};
          state.cache.set(d,c);
          loadGeometry(c,d,mat).catch(()=>{c.failed=true;});
          continue;
        }
        if (!c.loaded || c.failed) continue;
        const target=gl.ANY_SAMPLES_PASSED;
        if (c.query && gl.getQueryParameter(c.query,gl.QUERY_RESULT_AVAILABLE)) {
          c.visible=!!gl.getQueryParameter(c.query,gl.QUERY_RESULT);
          gl.deleteQuery(c.query); c.query=null;
          c.next=now+(c.visible?350:250);
        }
        // When hidden, submit only a depth-only bounding box at most four times a second.
        const probe=!c.visible;
        if (probe && (c.query || now<c.next)) continue;
        const object=probe?c.probe:c.group;
        c.group.visible=!probe;
        c.probe.visible=probe;
        object.position.set(x-ox,y,z-oz);
        const deg=d.angle+d.rpm*((Date.now()-d.epoch)/1000)*6;
        object.rotation[d.axis]=(deg%360)*Math.PI/180;
        const query=!c.query && now>=c.next && gl.createQuery && gl.createQuery();
        if (query) { gl.beginQuery(target,query); c.query=query; }
        try { v.renderer.render(c.scene,v.camera); }
        finally { if (query) gl.endQuery(target); }
      }
    } catch (error) {
      if (state) state.failed=true;
      console.warn('CIR BlueMap geometry disabled',error);
    }
  };
})();
