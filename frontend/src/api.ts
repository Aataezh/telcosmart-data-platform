export type User={id:string;email:string;name:string;role:'ADMIN'|'ANALYST'|'USER'};
let token=sessionStorage.getItem('telco_token')||'';
export function setToken(value:string){token=value;if(value)sessionStorage.setItem('telco_token',value);else sessionStorage.removeItem('telco_token')}
export async function api<T=any>(path:string,method='GET',data?:unknown):Promise<T>{
 const headers:Record<string,string>={};if(token)headers.Authorization='Bearer '+token;if(data!==undefined&&!(data instanceof FormData))headers['Content-Type']='application/json';
 const r=await fetch('/api/v1'+path,{method,headers,body:data===undefined?undefined:data instanceof FormData?data:JSON.stringify(data)});
 let result:any;try{result=await r.json()}catch{throw Error('Réponse du serveur indisponible (HTTP '+r.status+')')}
 if(!r.ok){if(r.status===401&&token){setToken(''); window.dispatchEvent(new Event('telco-expired'))}const d=result.detail;throw Error(typeof d==='string'?d:Array.isArray(d)?d.map(x=>x.loc?.slice(1).join('.')+': '+x.msg).join(' · '):'Erreur HTTP '+r.status)}
 return result;
}
export const percent=(x:number|null|undefined)=>x==null?'—':(x*100).toLocaleString('fr-FR',{maximumFractionDigits:1})+' %';
export const fmt=(x:number|null|undefined)=>x==null?'—':x.toLocaleString('fr-FR',{maximumFractionDigits:2});
