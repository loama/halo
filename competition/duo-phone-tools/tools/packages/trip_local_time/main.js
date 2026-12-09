function pad(n){return (n<10?"0":"")+n}
function hm(e){var d=new Date(e*1000);return pad(d.getHours())+":"+pad(d.getMinutes())}
function km(m){return m<1000?Math.round(m)+" m":(Math.round(m/100)/10)+" km"}
function denied(e){var m=String(e&&e.message||e);var no=m.indexOf("not allowed")>=0;
 return {text:{en:"I can't do that: "+m.replace(/^not allowed: /,""),es:no?"No puedo: Duo no tiene permiso para esto. Actívalo en Ajustes > Duo.":"No he podido hacerlo: "+m},data:{error:m}}}
function addr(p){return [p.street||p.name,p.locality].filter(function(x){return x}).join(", ")}
function run(input){
 try{var p=duo.call("location.place",{}),now=duo.call("time.now",{});
  var here=p.timeZone||now.zone,a=duo.call("time.offset",{zone:here,epoch:now.epoch}).offset,b=duo.call("time.offset",{zone:input.homeZone,epoch:now.epoch}).offset;}catch(e){return denied(e)}
 function clock(off){var d=new Date((now.epoch+off)*1000);return pad(d.getUTCHours())+":"+pad(d.getUTCMinutes())}
 var h=(a-b)/3600,abs=Math.abs(h),hs=abs===1?"hour":"hours",hes=abs===1?"hora":"horas";
 var en=h===0?"It's "+clock(a)+" here, the same time as at home.":"It's "+clock(a)+" here ("+here+"), "+abs+" "+hs+" "+(h>0?"ahead of":"behind")+" home, where it's "+clock(b)+".";
 var es=h===0?"Aquí son las "+clock(a)+", la misma hora que en casa.":"Aquí son las "+clock(a)+" ("+here+"), "+abs+" "+hes+" "+(h>0?"más":"menos")+" que en casa, donde son las "+clock(b)+".";
 return {text:{en:en,es:es},data:{zone:here,difference:h}};
}
