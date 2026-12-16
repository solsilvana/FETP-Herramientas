/* Observados/esperados de la hoja Tuberculosis del Excel aportado.
 * No confundir estas bandas de dispersión con un IC de la media.
 */
(function(root){function observedExpected(map,years,target){
 if(years.length<5||years.some(y=>y>=target))throw Error('Se necesitan al menos cinco años anteriores.');
 let rows=[];for(let w=1;w<=52;w++){
  let ws=[w===1?52:w-1,w,w===52?1:w+1],vals=years.flatMap(y=>ws.map(k=>map.get(y+'-'+k))),ok=vals.every(Number.isFinite),expected=ok?vals.reduce((a,b)=>a+b,0)/vals.length:null,sd=ok?Math.sqrt(vals.reduce((a,b)=>a+(b-expected)**2,0)/(vals.length-1)):null,observed=map.get(target+'-'+w)??null,cv=expected>0?sd/expected:null;
  rows.push({semana:w,observado:observed,esperado:expected,desviacion:sd,n_historia:vals.filter(Number.isFinite).length,razon:expected>0&&observed!==null?observed/expected:null,li:cv!==null?1-1.96*cv:null,ls:cv!==null?1+1.96*cv:null,referencia:1});
 }return rows;
}root.DengueMath={observedExpected};if(typeof module!=='undefined')module.exports=root.DengueMath;})(typeof window!=='undefined'?window:globalThis);
