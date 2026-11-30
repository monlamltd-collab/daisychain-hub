/* Proposed drawings use the same half-size trace as the walkthrough. */
'use strict';
const planJump = (() => {
  const art = { x: 64, z: 147, width: 350, height: 414 };
  const layouts = new Map([
    ['ground-1', ['ground', '1', 'rear']], ['ground-2', ['ground', '2', 'rear']],
    ['upper-a', ['flat', 'wing', 'side']], ['upper-b', ['flat', 'mezz', 'upper']]
  ]);
  const keys = ['plan', 'px', 'pz'];
  const clear = params => keys.forEach(key => params.delete(key));
  const inArt = (x, z) => Number.isFinite(x) && Number.isFinite(z) &&
    x >= art.x && x <= art.x + art.width && z >= art.z && z <= art.z + art.height;
  function read(params) {
    if (!keys.some(key => params.has(key))) return null;
    const plan = params.get('plan');
    const number = key => /^-?\d+(\.\d+)?$/.test(params.get(key) ?? '') ? Number(params.get(key)) : NaN;
    const x = number('px'), z = number('pz');
    return layouts.has(plan) && keys.every(key => params.getAll(key).length === 1) && inArt(x,z)
      ? { plan, x, z } : { error: 'This plan location is invalid. Choose another spot or use a named view.' };
  }
  function bind(root, activate, advise) {
    for (const link of root.querySelectorAll('a[data-plan]')) {
      const image = link.querySelector('img');
      link.addEventListener('click', event => {
        // Enter, assistive activation and modified clicks keep the named link.
        if (!event.detail || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.target !== image) return;
        const rect = image.getBoundingClientRect();
        const scale = Math.min(rect.width / art.width, rect.height / art.height);
        const x = art.x + (event.clientX - rect.left - (rect.width - art.width * scale) / 2) / scale;
        const z = art.z + (event.clientY - rect.top - (rect.height - art.height * scale) / 2) / scale;
        event.preventDefault();
        if (!inArt(x,z)) return advise('Click or tap on the drawing itself.');
        const url = new URL(link.href);
        url.searchParams.set('plan', link.dataset.plan);
        url.searchParams.set('px', x.toFixed(3));
        url.searchParams.set('pz', z.toFixed(3));
        activate(url);
      });
    }
  }
  // Best sample within 45 cm, allowing recovery from capsule clearance or small
  // fittings. The whole straight correction must stay in the same walkable domain
  // and must not cross a physical wall (even if its endpoint is clear).
  function nearest(x,z,safe,traversable) {
    if (!traversable(x,z)) return null;
    if (safe(x,z)) return {x,z};
    let best = null, distance = .45;
    for (let i = -10; i <= 10; i++) for (let j = -10; j <= 10; j++) {
      const dx = i*.045, dz = j*.045, d = Math.hypot(dx,dz);
      if (!d || d > distance || !safe(x+dx,z+dz)) continue;
      const steps = Math.ceil(d/.015);
      let clear = true;
      for (let k = 1; k <= steps; k++) if (!traversable(x+dx*k/steps,z+dz*k/steps)) { clear = false; break; }
      if (clear) { best = {x:x+dx,z:z+dz}; distance = d; }
    }
    return best;
  }
  function resolver({ P, inside, hall, wing, WING, loft, DECK, deckZ0, deckZ1,
    stairLip, mezzX, mezzJamb, wingJamb, wingN, radius, allowed, blockers, fittings }) {
    const rectangle = (x,z,a,b,c,d) => x >= a && x <= c && z >= b && z <= d;
    const inHall = (x,z) => inside([x,z],hall);
    const onStair = (x,z) => rectangle(x,z,.14,stairLip,1.86,5.40);
    const onLanding = (x,z) => rectangle(x,z,wingJamb[0],wingN,wingJamb[1],loft[0][1]) ||
      rectangle(x,z,.53,loft[0][1],mezzX,stairLip) ||
      rectangle(x,z,1.24,stairLip,mezzX,mezzJamb[1]);
    const onMezz = (x,z) => (inside([x,z],loft) && !rectangle(x,z,.53,stairLip,1.24,5.40)) ||
      rectangle(x,z,loft[2][0],deckZ0,DECK,deckZ1);
    const crossesWall = (x,z,level) => blockers.some(({a,b,r,level:L}) => {
      if (L !== level) return false;
      const dx=b[0]-a[0], dz=b[1]-a[1];
      const t=Math.min(1,Math.max(0,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz)));
      return Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz) <= r;
    });
    const clearance = Array.from({length:16}, (_,i) => [radius*Math.cos(i*Math.PI/8),radius*Math.sin(i*Math.PI/8)]);
    return target => {
      if (target.error) return target.error;
      const [x,z]=P(target.x,target.z), upper=target.plan.startsWith('upper');
      const level=!upper?0:inside([x,z],WING)?2:1;
      const onFloor = level===0 ? (x,z)=>inHall(x,z)||inside([x,z],wing) :
        level===2 ? (x,z)=>inside([x,z],WING) : onMezz;
      const restricted = (x,z) => onStair(x,z) || (upper && onLanding(x,z));
      if (restricted(x,z)) return upper ? 'The common landing and stair are look-only. Choose a flat or use the Common landing view.' :
        'The stair is look-only. Choose a room or use the Stair base view.';
      if (!onFloor(x,z)) return upper && inHall(x,z) ?
        'This area is open to the hall below. Select the ground plan to walk there.' :
        'That spot is outside the modelled rooms. Choose a spot inside the building.';
      const traversable = (a,b) => onFloor(a,b) && !restricted(a,b) && !crossesWall(a,b,level);
      const safe = (a,b) => allowed(a,b,level) && traversable(a,b) &&
        clearance.every(([dx,dz])=>onFloor(a+dx,b+dz)&&!restricted(a+dx,b+dz)) &&
        !fittings.some(({bounds:[x1,z1,x2,z2],upper})=>upper===!!level &&
          rectangle(a,b,x1-radius,z1-radius,x2+radius,z2+radius));
      const point=nearest(x,z,safe,traversable);
      if (!point) return 'No clear standing spot here. Choose an open spot inside the same room.';
      const yaw=level===2?-1.93:level===1?-1.36:inHall(x,z)?Math.PI/2:Math.PI;
      return {point:{...point,upper:level,yaw,pitch:0},message:point.x===x&&point.z===z?
        'Arrived at the selected plan spot.':'Arrived at a nearby clear spot.'};
    };
  }
  function mount(dialog, settings, resolve, arrive) {
    const advice=dialog.querySelector('#plans-advice');
    const advise=message=>{advice.textContent=message; advice.scrollIntoView({block:'nearest'});};
    for(const link of dialog.querySelectorAll('[data-plan],[data-plan-view]')) {
      const plan=link.dataset.plan ?? link.dataset.planView;
      const [key,value,view]=layouts.get(plan), params=new URLSearchParams(settings);
      clear(params);
      params.set(key,value);
      params.set('view',link.dataset.view ?? view);
      const url=new URL(link.href);
      url.search=params.toString();
      link.href=url;
    }
    dialog.addEventListener('close',()=>{advice.textContent='';});
    dialog.querySelector('#plans-help').hidden=false;
    bind(dialog,url=>{
      const target=read(url.searchParams);
      const [key,value]=layouts.get(target.plan);
      const selected=settings.get(key);
      const current=key==='ground' ? (selected==='2'?'2':'1') : (selected==='wing'?'wing':'mezz');
      if(current!==value) return location.assign(url);
      const result=resolve(target);
      if(!result.point) return advise(result);
      if(location.protocol!=='file:') history.replaceState(null,'',url);
      arrive(result);
      dialog.close();
    },advise);
  }
  return { bind, clear, layouts, read, resolver, mount };
})();
