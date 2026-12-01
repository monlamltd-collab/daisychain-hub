/* Camera choreography only. The viewer owns geometry, collision and manual controls. */
'use strict';
window.createGuidedTour = function ({viewpoints, allowed, clearPlan, setPose, release, focusControl, options}) {
  const $ = id => document.getElementById(id);
  const picker = $('tour-select-dialog'), panel = $('tour-player'), toggle = $('tour-pause');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const {openHall, lamaMezz, fullShrine, closed} = options;
  const schemes = [
    ['1', 'wing', '1A · Flexi-space · Lama above wing'], ['1', 'mezz', '1B · Flexi-space · Lama on mezzanine'],
    ['2', 'wing', '2A · Open hall · Lama above wing'], ['2', 'mezz', '2B · Open hall · Lama on mezzanine'],
  ];
  const current = schemes.find(([ground, flat]) => (ground === '2') === openHall && (flat === 'mezz') === lamaMezz);
  const condition = fullShrine ? 'Full shrine wall · Door infill subject to alternative escape and approvals' : 'Existing front doors retained';
  $('tour-configuration').textContent = current[2] + (!openHall ? ` · partition ${closed ? 'closed' : 'open'}` : '') + ' · Concept only';
  $('tour-condition').textContent = condition;
  $('tour-picker-condition').textContent = `Shrine setting stays the same: ${condition}. This tour cuts to upstairs views. You can walk the concept stair in manual mode.`;

  const stops = [
    ['reset', 'Shrine end', 'The Buddha end stays double height.'],
    ['rear', openHall ? 'Fixed rear service wall' : 'Flexi-space partition',
      openHall ? 'The open hall keeps its side windows; the WC lobby and stair have separate approaches.' : 'The movable partition lets the rear space host a parallel activity.'],
    ['court', 'Courtyard', 'The hall-side doorway faces the side building.'],
    ['social', 'Tea and catering', 'Cut to the side building: tea and seating beside a screened catering zone.'],
    ['lobby', 'WC approach', 'Cut to the separate WC approach. Clearances and accessibility are unverified.'],
    ['stairbase', 'Stair base', 'Cut to the stair foot. An independent exit route is unresolved.'],
    ['cutaway', 'Common landing · roof cutaway', 'Roof cutaway (look only): two separate flat doors share this landing.'],
    ['upper', `${lamaMezz ? 'Lama flat' : 'Retreat studio'} · mezzanine`, 'Cut into the mezzanine unit; this does not traverse the landing.'],
    ['side', `${lamaMezz ? 'Retreat studio' : 'Lama flat'} · above wing`, 'Cut to the separate wing unit. Fit, access and escape are unverified.'],
  ];
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = t => t * t * (3 - 2 * t);
  const distance = (a, b) => Math.hypot(b.x - a.x, b.z - a.z);
  const sweep = (a, b) => {
    if (a.upper !== 0 || b.upper !== 0) return false;
    const samples = Math.max(1, Math.ceil(distance(a, b) / .025));
    for (let j = 0; j <= samples; j++) {
      if (!allowed(lerp(a.x, b.x, j / samples), lerp(a.z, b.z, j / samples), 0)) return false;
    }
    return true;
  };
  // Only the hall and courtyard threshold are candidates for continuous travel.
  // Follow the centre aisle before turning toward the doorway; a diagonal clips Ground 1 seating.
  const courtApproach = {...viewpoints.court, z: viewpoints.rear.z, yaw: -Math.PI};
  const courtArrival = {...viewpoints.court, yaw: -Math.PI};
  const paths = [null, [viewpoints.reset, viewpoints.rear], [viewpoints.rear, courtApproach, courtArrival, viewpoints.court]];
  const routes = paths.map(path => {
    if (!path || !path.slice(1).every((p, i) => sweep(path[i], p))) return null;
    return path.slice(1).map((p, i) => ({from: path[i], to: p, seconds: Math.max(distance(path[i], p) / 1.45, 1.45)}));
  });

  let index = 0, elapsed = 0, leg = 0, legTime = 0, active = false, paused = false, direction = '';
  const message = text => { if (text !== direction) $('tour-direction').textContent = direction = text; };
  function arrive(i, note = '') {
    index = i; elapsed = leg = legTime = 0;
    const [view, label, caption] = stops[i];
    setPose({...viewpoints[view]});
    $('tour-stop-name').textContent = `${i + 1} / ${stops.length} · ${label}`;
    $('tour-next').textContent = i === stops.length - 1 ? 'Finish' : 'Next view';
    message([motion.matches ? 'Reduced motion · Discrete views.' : '', note, caption].filter(Boolean).join(' '));
  }
  function setPaused(value) {
    paused = value;
    toggle.textContent = value ? 'Resume' : 'Pause';
  }
  function stop(restoreFocus = false) {
    if (!active) return;
    const panelHadFocus = panel.contains(document.activeElement);
    active = false;
    panel.hidden = true;
    delete document.body.dataset.touring;
    if (restoreFocus || panelHadFocus) focusControl('tour-select');
  }
  function start(focus) {
    release();
    active = true;
    setPaused(false);
    arrive(0);
    panel.hidden = false;
    document.body.dataset.touring = '';
    if (focus) toggle.focus();
  }
  function next() {
    if (index === stops.length - 1) { stop(); return; }
    const discrete = motion.matches ? '' : 'Cut to next view.';
    arrive(index + 1, index < 3 ? discrete : '');
  }
  toggle.onclick = () => setPaused(!paused);
  $('tour-next').onclick = next;
  $('tour-stop').onclick = () => stop(true);
  motion.addEventListener('change', () => { if (active) arrive(index); });

  $('tour-select').onclick = () => {
    if (active) setPaused(true);
    release(); picker.showModal();
  };
  picker.addEventListener('close', () => { if (!active || !panel.contains(document.activeElement)) focusControl('tour-select'); });
  for (const scheme of schemes) {
    const [ground, flat, label] = scheme, button = document.createElement('button');
    button.type = 'button';
    button.textContent = `Start ${label}`;
    button.onclick = () => {
      if (scheme === current) { picker.close(); start(true); return; }
      const url = new URL(location.href);
      clearPlan(url.searchParams);
      url.searchParams.set('ground', ground);
      url.searchParams.set('flat', flat);
      url.hash = 'guided-tour';
      location.assign(url);
    };
    $('tour-choices').append(button);
  }
  if (location.hash === '#guided-tour') {
    history.replaceState(history.state, '', location.href.split('#')[0]);
    start(false);
  }

  function tick(dt, obstructed) {
    if (!active || paused || obstructed || picker.open || document.hidden) return;
    const nextIndex = index + 1;
    elapsed += dt;
    if (elapsed < (index === 0 ? 3.4 : 4.1)) return;
    if (nextIndex === stops.length) { stop(); return; }
    const route = !motion.matches && routes[nextIndex];
    if (!route) {
      arrive(nextIndex, !motion.matches && paths[nextIndex] ? 'Cut to view: connecting segment unavailable in this model setting.' : '');
      return;
    }
    message(`Moving to ${stops[nextIndex][1]}.`);
    const {from, to, seconds} = route[leg];
    legTime = Math.min(seconds, legTime + dt);
    const t = ease(legTime / seconds), delta = Math.atan2(Math.sin(to.yaw - from.yaw), Math.cos(to.yaw - from.yaw));
    setPose({...from, rearView: false, x: lerp(from.x, to.x, t), z: lerp(from.z, to.z, t), yaw: from.yaw + delta * t, pitch: lerp(from.pitch, to.pitch, t)});
    if (legTime === seconds) {
      leg++; legTime = 0;
      if (leg === route.length) arrive(nextIndex);
    }
  }
  return {tick, stop, pause: () => { if (active) setPaused(true); }};
};
