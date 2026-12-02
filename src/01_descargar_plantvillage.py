"""Descarga PlantVillage (Hugging Face, mohanty/PlantVillage) y extrae solo las imágenes de papa en color.
Registra la revisión (sha) del conjunto para reproducibilidad."""
import json, zipfile, sys, os
from huggingface_hub import hf_hub_download, HfApi
REPO='mohanty/PlantVillage'; OUT=sys.argv[1] if len(sys.argv)>1 else 'data_raw'
os.makedirs(OUT,exist_ok=True)
sha=HfApi().dataset_info(REPO).sha
zp=hf_hub_download(REPO,'data.zip',repo_type='dataset',revision=sha,local_dir=OUT)
for f in ['leaf_grouping/leaf-map.json','splits/color_train.txt','splits/color_test.txt','README.md']:
    hf_hub_download(REPO,f,repo_type='dataset',revision=sha,local_dir=OUT)
z=zipfile.ZipFile(zp)
names=[n for n in z.namelist() if 'Potato' in n and n.lower().endswith(('.jpg','.jpeg','.png')) and 'color' in n.lower().split('/')[0:3].__str__().lower()]
print('entradas de papa en color:',len(names))
for n in names: z.extract(n,os.path.join(OUT,'potato'))
json.dump({'repo':REPO,'revision':sha,'archivos_extraidos':len(names)},open(os.path.join(OUT,'fuente.json'),'w'),indent=1)
