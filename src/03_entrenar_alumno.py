"""Entrena el alumno de referencia (MobileNetV2, sin destilación) con la configuración de configs/alumno_base_papa.json.
Uso: python 03_entrenar_alumno.py <manifiesto_completo.csv> <semilla> <salida>"""
import sys,json,time,os,math,random,platform
import numpy as np,pandas as pd,torch,torch.nn as nn,torchvision,torchvision.models as M
from PIL import Image
import torchvision.transforms.v2 as T
man,seed,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
CRITERIO=os.environ.get('CRITERIO','sensibilidad')  # 'sensibilidad' (protocolo) o 'exactitud' (variante exploratoria)
cfg=json.load(open(os.path.join(os.path.dirname(__file__),'..','configs','alumno_base_papa.json')))
CL=cfg['datos']['clases']; IDX={c:i for i,c in enumerate(CL)}; LATE=IDX['Potato___Late_blight']
torch.set_num_threads(cfg['entrenamiento']['hilos_cpu']); torch.manual_seed(seed); np.random.seed(seed); random.seed(seed)
os.makedirs(out,exist_ok=True)
df=pd.read_csv(man); df=df[df.particion.isin(['train','val','test'])]
def cargar(rutas):
    return torch.stack([torch.from_numpy(np.asarray(Image.open(r).convert('RGB').resize((224,224),Image.BILINEAR))).permute(2,0,1) for r in rutas])
X,Y={}, {}
for p in ['train','val','test']:
    d=df[df.particion==p]; X[p]=cargar(d.ruta); Y[p]=torch.tensor([IDX[c] for c in d.clase])
mean=torch.tensor([0.485,0.456,0.406]).view(1,3,1,1); std=torch.tensor([0.229,0.224,0.225]).view(1,3,1,1)
norm=lambda x:((x.float()/255)-mean)/std
aug=T.Compose([T.RandomHorizontalFlip(),T.RandomVerticalFlip(),T.RandomRotation(20),T.ColorJitter(brightness=0.2,contrast=0.2)])
net=M.mobilenet_v2(weights=M.MobileNet_V2_Weights.IMAGENET1K_V2)
net.classifier[1]=nn.Linear(net.last_channel,len(CL))
opt=torch.optim.AdamW(net.parameters(),lr=cfg['entrenamiento']['lr']); lossf=nn.CrossEntropyLoss()
def evaluar(p):
    net.eval(); P=[];L=0
    with torch.no_grad():
        for i in range(0,len(X[p]),64):
            o=net(norm(X[p][i:i+64])); P.append(o); L+=lossf(o,Y[p][i:i+64]).item()*len(o)
    o=torch.cat(P); pred=o.argmax(1); y=Y[p]
    acc=(pred==y).float().mean().item(); sens=((pred==LATE)&(y==LATE)).sum().item()/max(1,(y==LATE).sum().item())
    return acc,sens,L/len(y),pred,o
best=(-1,-1,1e9); best_clave=(-1,-1,-1e9); sin_mejora=0; log=[]; t0=time.time()
for ep in range(1,cfg['entrenamiento']['epocas_max']+1):
    net.train(); perm=torch.randperm(len(X['train'])); tl=0
    for i in range(0,len(perm),cfg['entrenamiento']['lote']):
        b=perm[i:i+cfg['entrenamiento']['lote']]
        xb=torch.stack([aug(x) for x in X['train'][b]]); 
        opt.zero_grad(); l=lossf(net(norm(xb)),Y['train'][b]); l.backward(); opt.step(); tl+=l.item()*len(b)
    acc,sens,vl,_,_=evaluar('val')
    log.append(dict(epoca=ep,perdida_ent=tl/len(perm),perdida_val=vl,exactitud_val=acc,sens_tizon_tardio_val=sens,segundos=round(time.time()-t0)))
    print(log[-1],flush=True)
    clave=(sens,acc,-vl) if CRITERIO=='sensibilidad' else (acc,sens,-vl)
    if clave>best_clave:
        best_clave=clave; best=(sens,acc,vl); sin_mejora=0; torch.save(net.state_dict(),f'{out}/mejor.pt')
    else:
        sin_mejora+=1
        if sin_mejora>=cfg['entrenamiento']['parada_temprana']['paciencia']: break
net.load_state_dict(torch.load(f'{out}/mejor.pt'))
acc,sens,tl_,pred,o=evaluar('test')
d=df[df.particion=='test'].reset_index(drop=True)
pd.DataFrame({'archivo':d.ruta.map(os.path.basename),'clase_real':d.clase,'clase_pred':[CL[i] for i in pred.tolist()],'p_tardio':torch.softmax(o,1)[:,LATE].tolist()}).to_csv(f'{out}/predicciones_prueba.csv',index=False)
pd.DataFrame(log).to_csv(f'{out}/curva_entrenamiento.csv',index=False)
json.dump(dict(criterio_seleccion=CRITERIO,semilla=seed,epocas_ejecutadas=len(log),exactitud_prueba=acc,sensibilidad_tizon_tardio_prueba=sens,perdida_prueba=tl_,
 segundos_totales=round(time.time()-t0),entorno=dict(python=platform.python_version(),torch=torch.__version__,torchvision=torchvision.__version__,cpu_hilos=torch.get_num_threads(),maquina=platform.platform())),open(f'{out}/metricas.json','w'),indent=1)
print('PRUEBA',acc,sens)
