function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var list=duo.call("location.search",{query:input.query,near:"here",limit:Math.min(Math.max(input.limit,1),10)});}catch(e){return denied(e)}
 if(!list.length)return {text:{en:"Nothing found for "+input.query+" near you.",es:"No hay nada de "+input.query+" cerca de ti."},data:{count:0}};
 var en=[],es=[];
 for(var i=0;i<list.length;i++){var w=Math.max(1,Math.round((list[i].meters||0)/1.3/60));
  en.push(list[i].name+", "+km(list[i].meters||0)+" ("+w+" min walk)");es.push(list[i].name+", "+km(list[i].meters||0)+" ("+w+" min andando)");}
 return {text:{en:"Near you: "+en.join("; ")+".",es:"Cerca de ti: "+es.join("; ")+"."},data:{count:list.length,first:list[0].name}};
}
