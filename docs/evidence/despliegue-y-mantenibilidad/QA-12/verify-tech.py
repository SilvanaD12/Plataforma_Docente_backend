import argparse
import concurrent.futures
import datetime
import json
import re
import shlex
import subprocess
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin

parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
def run(argv, attempts=2):
    for _ in range(attempts):
        proc = subprocess.run(argv, capture_output=True, text=True)
        if proc.returncode == 0:
            break
    return proc

def dns(name, rr):
    argv = ['curl', '--suppress-connect-headers', '-fsS', '--max-time', '12', f'https://dns.google/resolve?name={name}&type={rr}']
    p = run(argv)
    if p.returncode:
        return '$ ' + shlex.join(argv) + '\n' + p.stderr.rstrip() + '\n'
    ans=json.loads(p.stdout)
    return '$ ' + shlex.join(argv) + '\n' + json.dumps({'Status':ans['Status'],'Answer':ans.get('Answer',[])}, ensure_ascii=False) + '\n'

def http(url, origin=None):
    argv=['curl','--suppress-connect-headers','-sS','--max-time','15','-D','-','-o','-' if url.endswith('/health') and url.startswith('https:') and not origin else '/dev/null',url]
    if origin:
        argv+=['-X','OPTIONS','-H',f'Origin: {origin}','-H','Access-Control-Request-Method: GET','-H','Access-Control-Request-Headers: authorization']
    proc=run(argv)
    selected=[l.rstrip() for l in proc.stdout.splitlines() if re.match(r'^(HTTP/|location:|access-control-allow-origin:|\{"status")',l,re.I)]
    result='\n'.join(selected)
    if proc.returncode: result += '\n'+proc.stderr.rstrip()
    return '$ '+shlex.join(argv)+'\n'+result+'\n'

class Scripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='script' and a.get('src'):
            self.scripts.append(a['src'])

def bundle():
    url='https://plataformadocente.tech/login'
    first=['curl','--suppress-connect-headers','-fsS','--max-time','15',url]
    p=run(first)
    out='$ '+shlex.join(first)+'\n'
    if p.returncode:
        return out+p.stderr.rstrip()+'\n'
    parser=Scripts();parser.feed(p.stdout)
    for src in parser.scripts:
        if not src.startswith('/assets/'):
            continue
        argv=['curl','--suppress-connect-headers','-fsS','--max-time','15',urljoin(url,src)]
        p=run(argv)
        out+='$ '+shlex.join(argv)+'\n'
        if p.returncode:
            out+=p.stderr.rstrip()+'\n';continue
        out+=f'bytes: {len(p.stdout.encode("utf-8"))}\n'
        for host in ('https://api.plataformadocente.tech','https://api.plataformadocente.dev','onrender.com'):
            out+=f'{host}: {host in p.stdout}\n'
    return out

jobs=[(dns,(name,rr)) for name,rr in [
 ('plataformadocente.tech','A'),('www.plataformadocente.tech','CNAME'),('api.plataformadocente.tech','CNAME')]]
jobs += [(http,(url,)) for url in [
 'http://plataformadocente.tech','https://plataformadocente.tech/login','https://www.plataformadocente.tech','http://api.plataformadocente.tech/health','https://api.plataformadocente.tech/health','https://plataforma-docente-frontend.vercel.app']]
jobs += [(http,('https://api.plataformadocente.tech/api/v1/courses',origin)) for origin in [
 'https://plataformadocente.tech','https://www.plataformadocente.tech','https://plataformadocente.dev','https://www.plataformadocente.dev']]
jobs.append((bundle,()))
with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
    results=list(pool.map(lambda j:j[0](*j[1]),jobs))
date=datetime.datetime.now(datetime.timezone.utc).isoformat()
args.out.write_text('QA-12 - comprobaciones públicas sin autenticación\nUTC: '+date+'\nEntorno: Linux, curl y Python 3, desde una conexión externa con proxy de salida.\nSe conservan los estados, Location y CORS de las respuestas, así como las respuestas DNS y el resultado de inspeccionar el bundle. No se imprimen cabeceras ni credenciales de sesión.\nSe omiten las cabeceras CONNECT del proxy para mostrar los estados HTTP del destino.\n\n'+'\n'.join(results),encoding='utf-8')
