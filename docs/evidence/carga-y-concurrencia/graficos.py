"""Gráficos de QA-06 y QA-17 a partir de los archivos de esta carpeta.

Uso, desde la raíz del repositorio (necesita matplotlib y numpy, que no instala la CI):
    python docs/evidence/carga-y-concurrencia/graficos.py

Escribe QA-17/graficos/*.png y QA-06/graficos/*.png. No usa la red ni ninguna clave.
"""

import csv, json, os, re
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False})
BLUE,RED,GRAY,GREEN="#2a6f97","#c8553d","#8a8f98","#4d8b55"
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT=""
for carpeta in ("QA-17/graficos","QA-06/graficos"):
    os.makedirs(carpeta,exist_ok=True)
steps=[10,25,50,100]
fmt=lambda v:(f"{v:.1f}").replace(".",",")
ROUTES=[("GET /api/v1/courses","GET /courses"),("GET /api/v1/documents/search","GET /documents/search"),
        ("POST /api/v1/generation-requests","POST /generation-requests"),("GET /api/v1/generation-requests/[id]","GET /generation-requests/[id]")]
stats={}
for n in steps:
    rows={r["Name"]:r for r in csv.DictReader(open(f"QA-17/{n}u_stats.csv"))}
    stats[n]=rows
# 1 resumen
u=[str(s) for s in steps]
p95=[max(float(stats[n][k]["95%"]) for k,_ in ROUTES) for n in steps]
rps=[sum(float(stats[n][k]["Requests/s"]) for k,_ in ROUTES) for n in steps]
fig,(a,b)=plt.subplots(1,2,figsize=(7.5,3.2),dpi=200)
r=a.bar(u,p95,color=BLUE,width=0.55)
for x,v in zip(r,p95): a.text(x.get_x()+x.get_width()/2,v+2,f"{v:.0f} ms",ha="center",fontsize=8)
a.set_ylim(0,100); a.set_title("p95 más alto de las 4 rutas (meta < 1 000 ms)"); a.set_xlabel("Usuarios simultáneos"); a.set_ylabel("ms")
b.plot(u,rps,color=RED,marker="o")
for x,v in zip(u,rps): b.text(x,v+2.5,fmt(v),ha="center",fontsize=8)
b.set_ylim(0,60); b.set_title("Peticiones por segundo (0 errores)"); b.set_xlabel("Usuarios simultáneos"); b.set_ylabel("req/s")
fig.tight_layout(); fig.savefig(OUT+"QA-17/graficos/qa17-resumen.png"); plt.close()
# 2 p95 por ruta
fig,ax=plt.subplots(figsize=(7.5,3.4),dpi=200)
cols=[BLUE,"#61a5c2",RED,GREEN]; w=0.2; x=np.arange(len(steps))
for i,(k,lab) in enumerate(ROUTES):
    vals=[float(stats[n][k]["95%"]) for n in steps]
    bars=ax.bar(x+(i-1.5)*w,vals,w,color=cols[i],label=lab)
    for bb,v in zip(bars,vals): ax.text(bb.get_x()+w/2,v+1,f"{v:.0f}",ha="center",fontsize=6.5)
ax.set_xticks(x,[f"{n} usuarios" for n in steps]); ax.set_ylabel("p95 (ms)"); ax.set_ylim(0,90)
ax.set_title("p95 por ruta y escalón"); ax.legend(fontsize=7,frameon=False,ncol=2,loc="upper left")
fig.tight_layout(); fig.savefig(OUT+"QA-17/graficos/qa17-p95-por-ruta.png"); plt.close()
# 3 evolucion
fig,axs=plt.subplots(2,2,figsize=(7.5,5),dpi=200)
for ax,n in zip(axs.flat,steps):
    h=list(csv.DictReader(open(f"QA-17/{n}u_stats_history.csv")))
    t0=int(h[0]["Timestamp"]); t=[(int(r["Timestamp"])-t0) for r in h]
    users=[int(r["User Count"]) for r in h]; rr=[float(r["Requests/s"]) for r in h]; ff=[float(r["Failures/s"]) for r in h]
    ax.plot(t,rr,color=RED,lw=1,label="req/s (todas las filas)")
    ax.plot(t,ff,color="black",lw=1,ls=":",label="fallos/s")
    ax2=ax.twinx(); ax2.plot(t,users,color=BLUE,lw=1.5,label="usuarios"); ax2.set_ylim(0,n*1.15)
    ax2.spines["top"].set_visible(False)
    ax.set_title(f"{n} usuarios"); ax.set_xlabel("segundos"); ax.set_ylabel("req/s"); ax2.set_ylabel("usuarios",color=BLUE)
    if n==10:
        h1,l1=ax.get_legend_handles_labels(); h2,l2=ax2.get_legend_handles_labels()
        ax.legend(h1+h2,l1+l2,fontsize=6.5,frameon=False,loc="center right")
fig.suptitle("Evolución de cada escalón (subida de 5 usuarios/s y 3 minutos de carga)",fontsize=9)
fig.tight_layout(); fig.savefig(OUT+"QA-17/graficos/qa17-evolucion.png"); plt.close()
# 4 BD
fig,(a,b)=plt.subplots(1,2,figsize=(7.5,3),dpi=200)
for n,c in zip(steps,[GRAY,"#61a5c2",BLUE,RED]):
    txt=open(f"QA-17/docker-stats-{n}u.txt").read()
    cpu=[float(m) for m in re.findall(r"backend-db-1\s+([\d.]+)%",txt)]
    mem=[float(m) for m in re.findall(r"backend-db-1\s+[\d.]+%\s+([\d.]+)MiB",txt)]
    xs=[i*30 for i in range(len(cpu))]
    a.plot(xs,cpu,marker="o",ms=3,color=c,label=f"{n} u"); b.plot(xs[:len(mem)],mem,marker="o",ms=3,color=c,label=f"{n} u")
a.set_title("CPU de la base de datos"); a.set_ylabel("%"); a.set_xlabel("segundos"); a.set_ylim(0,20)
b.set_title("Memoria de la base de datos"); b.set_ylabel("MiB"); b.set_xlabel("segundos"); b.set_ylim(0,70)
a.legend(fontsize=7,frameon=False,ncol=2)
fig.tight_layout(); fig.savefig(OUT+"QA-17/graficos/qa17-base-de-datos.png"); plt.close()
# QA-06
runs=[("16/11/2026","QA-06/load-rules-20261116T063405Z.json",GRAY),("03/12/2026","QA-06/load-rules-20261204T021911Z.json",BLUE)]
fig,(a,b)=plt.subplots(1,2,figsize=(7.5,3.2),dpi=200)
x=np.arange(5)
for i,(lab,f,c) in enumerate(runs):
    d=json.load(open(f))
    ms=[p["ms"] for p in sorted(d["posts"],key=lambda p:p["teacher"])]
    bars=a.bar(x+(i-0.5)*0.38,ms,0.38,color=c,label=lab)
    for bb,v in zip(bars,ms): a.text(bb.get_x()+0.19,v+3,f"{v:.0f}",ha="center",fontsize=6.5)
    dur=[]
    for p in sorted(d["posts"],key=lambda p:p["teacher"]):
        r=next(r for r in d["requests"] if r["id"]==p["requestId"]); dur.append(r["durationSeconds"])
    bars=b.bar(x+(i-0.5)*0.38,dur,0.38,color=c,label=lab)
    for bb,v in zip(bars,dur): b.text(bb.get_x()+0.19,v+0.03,fmt(v),ha="center",fontsize=6.5)
a.set_xticks(x,[f"D{i+1}" for i in range(5)]); a.set_ylim(0,150); a.set_ylabel("ms"); a.set_xlabel("Docente")
a.set_title("POST /generation-requests (meta p95 < 500 ms)"); a.legend(fontsize=7,frameon=False,ncol=2,loc="upper left")
b.set_xticks(x,[f"D{i+1}" for i in range(5)]); b.set_ylabel("segundos"); b.set_xlabel("Docente"); b.set_ylim(0,2.3)
b.set_title("Pedido creado → terminado")
fig.tight_layout(); fig.savefig(OUT+"QA-06/graficos/qa06-tiempos.png"); plt.close()
