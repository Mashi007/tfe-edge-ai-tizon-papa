"""Agrega las predicciones de prueba de todas las semillas: exactitud, sensibilidad y especificidad por clase, IC de Wilson (simple y con efecto de diseño 2)."""
import sys,glob,json,math,numpy as np,pandas as pd
CL=['Potato___healthy','Potato___Early_blight','Potato___Late_blight']
def wilson(x,n,deff=1.0,z=1.96):
    ne=n/deff; p=x/n; d=1+z*z/ne; c=(p+z*z/(2*ne))/d; h=z*math.sqrt(p*(1-p)/ne+z*z/(4*ne*ne))/d
    return max(0,c-h),min(1,c+h)
res=[]; out={}
for f in sorted(glob.glob(sys.argv[1]+'/semilla*/predicciones_prueba.csv')):
    s=f.split('/')[-2]; d=pd.read_csv(f); n=len(d)
    acc_x=int((d.clase_real==d.clase_pred).sum())
    r=dict(semilla=s,n=n,exactitud=acc_x/n,exactitud_IC_wilson=wilson(acc_x,n),exactitud_IC_wilson_deff2=wilson(acc_x,n,2))
    for c in CL:
        pos=d[d.clase_real==c]; neg=d[d.clase_real!=c]
        tp=int((pos.clase_pred==c).sum()); tn=int((neg.clase_pred!=c).sum())
        r[f'sens_{c}']=(tp,len(pos),tp/len(pos),wilson(tp,len(pos)),wilson(tp,len(pos),2))
        r[f'espec_{c}']=(tn,len(neg),tn/len(neg))
    r['matriz']=pd.crosstab(d.clase_real,d.clase_pred).reindex(index=CL,columns=CL,fill_value=0).values.tolist()
    res.append(r)
acc=[r['exactitud'] for r in res]; sl=[r['sens_Potato___Late_blight'][2] for r in res]
out=dict(semillas=res,resumen=dict(n_semillas=len(res),exactitud_media=float(np.mean(acc)),exactitud_sd=float(np.std(acc,ddof=1)) if len(acc)>1 else None,
  sens_tizon_tardio_media=float(np.mean(sl)),sens_tizon_tardio_sd=float(np.std(sl,ddof=1)) if len(sl)>1 else None))
json.dump(out,open(sys.argv[1]+'/resumen_prueba.json','w'),indent=1,ensure_ascii=False)
print(json.dumps(out['resumen'],indent=1))
for r in res: print(r['semilla'],round(r['exactitud'],4),r['sens_Potato___Late_blight'][:3],[round(x,3) for x in r['sens_Potato___Late_blight'][3]],r['matriz'])
