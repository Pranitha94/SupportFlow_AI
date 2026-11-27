import {useEffect,useState} from 'react';
import {AlertCircle,RotateCw,ArrowUpRight} from 'lucide-react';
export const display=(s:string)=>s.replaceAll('_',' ');
export const when=(s:string)=>new Date(s).toLocaleString(undefined,{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});
export function Badge({value}:{value:string}){return <span className={`badge ${value}`}><i/>{display(value)}</span>}
export function ErrorPanel({message,retry}:{message:string;retry?:()=>void}){return <div className="error" role="alert"><AlertCircle size={17}/><span>{message}</span>{retry&&<button onClick={retry}><RotateCw size={14}/>Retry</button>}</div>}
export function Loading(){return <div className="loading" role="status"><span className="spinner"/>Loading workspace…</div>}
export function Empty({title,children}:{title:string;children?:React.ReactNode}){return <div className="empty"><ArrowUpRight size={24}/><h3>{title}</h3><p>{children||'Try a different filter or create a ticket to get started.'}</p></div>}
export function useResource<T>(load:()=>Promise<T>,key:string){
 const [data,setData]=useState<T>();const [error,setError]=useState('');const [loading,setLoading]=useState(true);const [revision,setRevision]=useState(0);
 useEffect(()=>{let active=true;setLoading(true);setError('');load().then(d=>{if(active)setData(d)}).catch(e=>{if(active)setError(e.message)}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[key,revision]);
 return {data,error,loading,reload:()=>setRevision(v=>v+1)};
}
export function PageHeading({eyebrow,title,description,action}:{eyebrow:string;title:string;description:string;action?:React.ReactNode}){return <header className="page-heading"><div><div className="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{description}</p></div>{action}</header>}
