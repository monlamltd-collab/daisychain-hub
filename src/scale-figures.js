'use strict';

// Anonymous, metre-scale figures, built once and drawn as one opaque range.
// Local axes: +Y up, +Z forward. Ring rows are [height, half-width, half-depth, forward offset].
const addScaleFigures = (tri, {openHall, closed}) => {
  const sub = (a,b) => a.map((x,i) => x-b[i]);
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const unit = a => {const l = Math.hypot(...a) || 1; return a.map(x => x/l);};
  const Y = [0,1,0], X = [1,0,0], Z = [0,0,1];
  const shoe = [.16,.14,.13], seam = [.28,.22,.18];

  function person({x,z,heading,height=1,shirt,pants,skin,hair,seated=false,style=0}) {
    const c = Math.cos(heading), s = Math.sin(heading);
    const rotate = ([a,b,d]) => [a*c+d*s,b,d*c-a*s];
    const place = p => rotate(p).map((v,i) => v*height+[x,0,z][i]);
    function surface(o,up,right,front,rows,color,sides=10) {
      const rings = rows.map(([h,w,d,t=0]) => Array.from({length:sides},(_,i) => {
        const a = i*2*Math.PI/sides;
        return o.map((v,k) => v+up[k]*h+right[k]*w*Math.cos(a)+front[k]*(d*Math.sin(a)+t));
      }));
      const last = rings.length-1;
      const pts = rings.map((ring,j) => ring.map((p,i) => {
        const k = rows[j][1] ? j : j+(j===0?1:-1);
        const around = sub(rings[k][(i+1)%sides],rings[k][(i+sides-1)%sides]);
        const normal = unit(cross(sub(rings[Math.min(j+1,last)][i],rings[Math.max(0,j-1)][i]),around));
        return [place(p),rotate(normal)];
      }));
      const face = (a,b,d) => tri(a[0],b[0],d[0],color,[a[1],b[1],d[1]]);
      for(let j=0;j<last;j++) for(let i=0;i<sides;i++) {
        const n = (i+1)%sides, a = pts[j], b = pts[j+1];
        if(rows[j+1][1]) face(a[i],b[i],b[n]);
        if(rows[j][1]) face(a[i],b[n],a[n]);
      }
    }
    const body = (o,rows,color,n) => surface(o,Y,X,Z,rows,color,n);
    function limb(a,b,w,d,W,D,col) {
      const v = sub(b,a), l = Math.hypot(...v), up = unit(v);
      const front = unit(cross(Math.abs(up[0])>.85?Z:X,up)), right = cross(up,front);
      surface(a,up,right,front,[[-w*.52,0,0],[0,w,d],[l*.47,(w+W)*.51,(d+D)*.51],[l,W,D],[l+W*.63,0,0]],col,8);
    }
    function oval(o,w,h,d,color,n=8) {
      const r = Math.SQRT1_2;
      body(o,[[-h,0,0],[-r*h,r*w,r*d],[0,w,d],[r*h,r*w,r*d],[h,0,0]],color,n);
    }

    // The pelvis rests on the cushion (or floor); the ankles stay at floor height.
    const drop = seated ? .764-(closed?.164/height:0) : 0;
    body([0,.87-drop,0],[[-.10,0,0],[-.065,.143,.097],[.015,.163,.111],[.090,.149,.104],[.13,0,0]],pants);
    body([0,.96-drop,0],[[-.062,0,0],[-.06,.163,.115],[-.04,.166,.117],[.07,.145,.101],[.22,.177,.115,.008],[.33,.196,.108],[.375,.157,.092],[.402,.075,.067],[.412,0,0]],shirt,12);
    const collar = shirt.map(v=>v*.68);
    body([0,1.35-drop,.011],[[-.012,0,0],[0,.075,.060],[.025,.065,.057],[.034,0,0]],collar);
    oval([0,1.382-drop,.010],.055,.081,.052,skin);
    body([0,1.52-drop,.021],[[-.103,0,0,.027],[-.078,.046,.054,.026],[-.042,.074,.071,.014],[.012,.082,.082,.005],[.065,.079,.080],[.103,.055,.058],[.117,0,0]],skin,12);
    body([0,1.532-drop,.012],[[style===1?-.088:-.051,0,0,-.053],[-.044,.070,.051,-.043],[.008,.086,.076,-.018],[.067,.084,.086,0],[.107,.061,.061],[.122,0,0]],hair,12);
    if(style===1) oval([.015,1.574-drop,-.078],.052,.053,.043,hair);
    oval([0,1.513-drop,.101],.019,.027,.021,skin,6);
    for(const side of [-1,1]) {
      const a = side*.036;
      oval([side*.080,1.509-drop,.009],.015,.027,.019,skin,6);
      oval([a,1.538-drop,.092],.018,.004,.005,seam,6);
    }

    const cuff = shirt.map(v=>v*.90);
    for(const side of [-1,1]) {
      const shoulder = [side*.155,1.283-drop,0];
      const elbow = seated ? [side*.218,.398-(drop-.64),.055] : [side*.216,1.035,style===1?.035:-.004];
      const wrist = seated ? [side*.124,closed?.265:.210,.218] : style===1 ? [side*.155,.907,.127] : [side*.201,.824,.023+(side===1?.046:0)];
      limb(shoulder,elbow,.076,.071,.049,.049,shirt);
      const sleeve = elbow.map((v,i)=>v*.23+wrist[i]*.77);
      limb(elbow,sleeve,.050,.048,.039,.038,shirt);
      limb(sleeve,wrist,.040,.038,.033,.032,cuff);
      const hand = wrist.map((v,i)=>v+(v-elbow[i])*.27);
      limb(wrist,hand,.034,.025,.032,.023,skin);
      if(seated) {
        const knee = [side*.306,closed?.157:.10,.173], ankle = [-side*.105,.067,.300+(side===1?.088:0)];
        limb([side*.082,closed?.235:.097,.016],knee,.095,.085,.080,.075,pants);
        limb(knee,ankle,.078,.070,.048,.047,pants);
        oval([ankle[0],.044,ankle[2]+.016],.061,.039,.092,shoe);
      } else {
        const offset = side===1?.071:-.048, knee = [side*.096,.47,offset*.7], ankle = [side*.118,.102,offset];
        limb([side*.086,.843,0],knee,.092,.091,.065,.066,pants);
        limb(knee,ankle,.065,.065,.045,.047,pants);
        body([ankle[0],0,offset+.048],[[.008,0,0],[.013,.064,.119],[.046,.066,.120],[.077,.058,.102,-.010],[.114,.043,.056,-.043],[.123,0,0,-.046]],shoe);
      }
    }
  }

  // Seats align with two existing cushions when present; all figures avoid the centre aisle and shrine platform.
  person({x:10.25,z:4.35,heading:1.55,height:1.04,seated:true,
    shirt:[.325,.45,.54],pants:[.21,.24,.27],skin:[.66,.46,.33],hair:[.14,.108,.085]});
  person({x:11.07,z:2.10,heading:1.32,height:.98,seated:true,style:1,
    shirt:[.53,.30,.25],pants:[.29,.28,.26],skin:[.51,.33,.25],hair:[.115,.090,.075]});
  // Rear: use a different side for the open hall, clear of service and stair door approaches.
  person({x:openHall?4.64:4.57,z:openHall?1.32:4.21,heading:openHall?1.12:.89,height:1.06,
    shirt:[.37,.43,.32],pants:[.27,.27,.28],skin:[.78,.58,.43],hair:[.28,.23,.20]});
  // Tea tables: off the side of the outer table, away from both catering and lobby routes.
  person({x:4.90,z:-3.78,heading:-1.19,height:.99,style:1,
    shirt:[.59,.46,.33],pants:[.25,.31,.29],skin:[.63,.43,.31],hair:[.21,.16,.12]});
};
