import fs from 'node:fs';
const file=process.argv[2];
const b=fs.readFileSync(file);
const n=b.readUInt32LE(80),points=[],indices=new Uint32Array(3*n),map=new Map(),edges=new Map();
for(let i=0;i<n;i++) for(let j=0;j<3;j++){
  const p=84+50*i+12+12*j,xyz=[0,1,2].map(d=>b.readFloatLE(p+4*d));
  const key=xyz.join(',');
  let k=map.get(key);
  if(k===undefined){k=points.length;map.set(key,k);points.push(xyz);}
  indices[3*i+j]=k;
}
for(let i=0;i<n;i++)for(let j=0;j<3;j++){
  const a=indices[3*i+j],b=indices[3*i+(j+1)%3];
  const key=a<b?`${a},${b}`:`${b},${a}`;
  const previous=edges.get(key) || {count:0,balance:0};
  previous.count++;previous.balance+=a<b?1:-1;edges.set(key,previous);
}
const problems=[...edges].filter(([k,v])=>v.count!==2 || v.balance!==0);
const counts={};
for(const [k,v] of problems){const key=`${v.count}/${v.balance}`;counts[key]=(counts[key]||0)+1;}
console.log({file,triangles:n,vertices:points.length,badEdges:problems.length,counts});
for(const [key,value] of problems.slice(0,30)) {
  const [a,b]=key.split(',').map(Number);
  console.log(value,points[a],points[b]);
}
if (problems.length) process.exitCode = 1;
