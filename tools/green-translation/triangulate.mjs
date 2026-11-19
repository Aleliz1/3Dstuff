import fs from 'node:fs';
import {ShapeUtils,Vector2} from 'three';
const rings=JSON.parse(fs.readFileSync(0,'utf8')).map(r=>r.map(([x,y])=>new Vector2(x,y)));
console.log(JSON.stringify(ShapeUtils.triangulateShape(rings[0],rings.slice(1))));
