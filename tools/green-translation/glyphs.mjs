import opentype from 'opentype.js';
import * as THREE from 'three';
import ManifoldModule from 'manifold-3d';
import fs from 'node:fs';
const fontCandidates=[
  process.env.ARIAL_TTF,
  'C:\\Windows\\Fonts\\arial.ttf',
  '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
  '/usr/share/fonts/dejavu/DejaVuSans.ttf',
];
const fontPath=fontCandidates.find(candidate=>candidate&&fs.existsSync(candidate));
if(!fontPath) throw new Error('No TrueType font found for lettering');
const font=opentype.loadSync(fontPath);
const label=process.argv[2];
const path=new THREE.ShapePath();
for(const c of font.getPath(label,0,0,8).commands) {
  if(c.type==='M')path.moveTo(c.x,-c.y);
  else if(c.type==='L')path.lineTo(c.x,-c.y);
  else if(c.type==='Q')path.quadraticCurveTo(c.x1,-c.y1,c.x,-c.y);
  else if(c.type==='C')path.bezierCurveTo(c.x1,-c.y1,c.x2,-c.y2,c.x,-c.y);
  else if(c.type==='Z')path.currentPath.closePath();
}
const shapes=path.toShapes().map(s=>{
  const p=s.extractPoints(16);
  return [p.shape,...p.holes].map(r=>{
    const a=r.map(p=>[p.x,p.y]);
    if(a.length>1&&a[0][0]===a.at(-1)[0]&&a[0][1]===a.at(-1)[1])a.pop();
    return a;
  });
});
const pts=shapes.flat(3), xs=pts.filter((_,i)=>i%2===0),ys=pts.filter((_,i)=>i%2===1);
const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
const scale=Math.min(38/(xmax-xmin),5.5/(ymax-ymin));
const tx=22.5-xmax*scale,ty=-20.8-(ymin+ymax)*scale/2;
const polygons=[];
for(const shape of shapes) for(let i=0;i<shape.length;i++) {
  let ring=shape[i].map(([x,y])=>[x*scale+tx,y*scale+ty]);
  const signed=ring.reduce((sum,p,j)=>{const q=ring[(j+1)%ring.length];return sum+p[0]*q[1]-q[0]*p[1]},0);
  if((i===0&&signed<0)||(i>0&&signed>0)) ring=ring.reverse();
  polygons.push(ring);
}
const lib=await ManifoldModule();lib.setup();
const merged=new lib.CrossSection(polygons,'Positive').toPolygons();
const mergedPath=new THREE.ShapePath();
for(const ring of merged) {
  mergedPath.moveTo(ring[0][0],ring[0][1]);
  for(const [x,y] of ring.slice(1))mergedPath.lineTo(x,y);
  mergedPath.currentPath.closePath();
}
const result=mergedPath.toShapes(true).map(s=>{
  const p=s.extractPoints();
  return [p.shape,...p.holes].map(r=>{
    const a=r.map(p=>[p.x,p.y]);
    if(a.length>1&&a[0][0]===a.at(-1)[0]&&a[0][1]===a.at(-1)[1])a.pop();
    return a;
  });
});
console.log(JSON.stringify(result));
