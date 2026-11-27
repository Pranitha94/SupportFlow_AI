let token=sessionStorage.getItem('supportflow-token')||'';
export function setToken(value:string){token=value;if(value)sessionStorage.setItem('supportflow-token',value);else sessionStorage.removeItem('supportflow-token')}
export class ApiError extends Error {constructor(public status:number,message:string){super(message)}}
export async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 const response=await fetch('/api'+path,{...options,headers:{'Content-Type':'application/json',...(token?{Authorization:`Bearer ${token}`} :{}),...options.headers}});
 const data=await response.json();
 if(!response.ok){if(response.status===401)window.dispatchEvent(new Event('session-expired'));throw new ApiError(response.status,data.error?.message||'Request failed')}
 return data as T;
}
export function send<T>(path:string,body:unknown,method='POST'){return api<T>(path,{method,body:JSON.stringify(body)})}
