const assert=require('node:assert/strict'),{observedExpected}=require('../assets/js/dengue_math.js'),f=require('./mmwr_fixture.json');
let map=new Map();f.years.forEach((y,i)=>f.weeks.forEach((w,j)=>map.set(y+'-'+w,f.values[i][j])));map.set('2019-1',f.observed);
let r=observedExpected(map,f.years,2019)[0];for(let [k,v] of [['esperado',f.expected],['desviacion',f.sd],['razon',f.ratio],['li',f.li],['ls',f.ls]])assert.ok(Math.abs(r[k]-v)<1e-8,k+' no coincide con Excel');
assert.equal(r.n_historia,18);map.delete('2013-52');assert.equal(observedExpected(map,f.years,2019)[0].razon,null);
f.years.forEach(y=>f.weeks.forEach(w=>map.set(y+'-'+w,0)));assert.equal(observedExpected(map,f.years,2019)[0].razon,null);
assert.throws(()=>observedExpected(map,[2019],2019));console.log('O/E: 9 verificaciones aprobadas, incluidos los valores originales del Excel.');
