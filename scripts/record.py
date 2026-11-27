"""Run a command, preserve real stdout and exit status as evidence."""
import subprocess,sys,json,datetime,pathlib
root=pathlib.Path(__file__).resolve().parents[1]
p=root/'artifacts/verification.json'
p.parent.mkdir(exist_ok=True)
data=json.loads(p.read_text()) if p.exists() else {'runs':[]}
command=sys.argv[1:]
r=subprocess.run(command,cwd=root,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
print(r.stdout)
data['runs'].append({'command':subprocess.list2cmdline(command),'return_code':r.returncode,'executed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'output':r.stdout})
p.write_text(json.dumps(data,indent=2),encoding='utf-8')
sys.exit(r.returncode)
