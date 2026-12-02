"""Construye el manifiesto de papa (ruta, clase, leaf_id, partición) y la partición de validación agrupada por hoja."""
import json,os,sys,collections,pandas as pd,numpy as np
from sklearn.model_selection import StratifiedGroupKFold
RAW=sys.argv[1]; OUT=sys.argv[2]
lm=json.load(open(f'{RAW}/leaf_grouping/leaf-map.json'))
def key(path):
    stem=os.path.basename(path).rsplit('.',1)[0]
    return stem.split('___',1)[1].lower()
rows=[]
for split in ['train','test']:
    for l in open(f'{RAW}/splits/color_{split}.txt'):
        l=l.strip()
        if 'Potato' not in l: continue
        cls=l.split('/')[2]; k=key(l); v=lm.get(k)
        leaf=v[0] if v else f'sin_grupo:{k}'
        rows.append(dict(ruta=f'{RAW}/potato/'+l,clase=cls,leaf_id=leaf,particion_oficial=split))
df=pd.DataFrame(rows)
assert df.ruta.map(os.path.exists).all(),'faltan archivos'
df['particion']=df.particion_oficial
# Hojas del entrenamiento oficial que comparten leaf_id con la prueba (colisión de claves en leaf-map para papa sana): se excluyen por prudencia
te_leaf=set(df[df.particion_oficial=='test'].leaf_id)
df.loc[(df.particion_oficial=='train')&df.leaf_id.isin(te_leaf),'particion']='excluida'
tr=df[df.particion=='train'].reset_index()
y=tr.clase.astype('category').cat.codes
sgkf=StratifiedGroupKFold(n_splits=6,shuffle=True,random_state=0)
_,val_idx=next(sgkf.split(tr,y,tr.leaf_id))
df.loc[tr.loc[val_idx,'index'],'particion']='val'
df.drop(columns='ruta').assign(archivo=df.ruta.map(os.path.basename)).drop(columns='particion_oficial').to_csv(f'{OUT}/manifiesto_papa.csv',index=False)
df.to_csv('/tmp/manifiesto_completo.csv',index=False)
print(pd.crosstab(df.particion,df.clase))
g=df.groupby('leaf_id').particion.nunique(); print('hojas en más de una partición:',int((g>1).sum()))
print('sin grupo:',int(df.leaf_id.str.startswith('sin_grupo').sum()))
