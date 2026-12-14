import sys, importlib.util, numpy as np, cv2
from PIL import Image
ROOT='.'; d='public/images/personnages/fred/'
sc=np.asarray(Image.open(d+'gloriole-scene.png').convert('RGBA')).astype(np.float32)
cut=np.asarray(Image.open(d+'gloriole-cutout.png').convert('RGBA')).astype(np.float32)
k=0.25
small=lambda im: cv2.resize(im[..., :3]*(im[..., 3:]/255), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
r=cv2.matchTemplate(small(sc), small(cut), cv2.TM_SQDIFF); _,_,(mx,my),_=cv2.minMaxLoc(r)
best=None; m=cut[...,3]>200
for dy in range(int(my/k)-6,int(my/k)+7):
    for dx in range(int(mx/k)-6,int(mx/k)+7):
        if dx<0 or dy<0 or dx+cut.shape[1]>sc.shape[1] or dy+cut.shape[0]>sc.shape[0]: continue
        e=np.abs(sc[dy:dy+cut.shape[0],dx:dx+cut.shape[1],:3][m]-cut[...,:3][m]).mean()
        if best is None or e<best[0]: best=(e,dx,dy)
_,dx,dy=best
obj=sc.copy(); enleve=np.zeros(sc.shape[:2],np.uint8); enleve[dy:dy+cut.shape[0],dx:dx+cut.shape[1]]=cut[...,3]>20
enleve=cv2.dilate(enleve,np.ones((5,5),np.uint8))
obj[...,3][enleve>0]=0
reste=(obj[...,3]>20).astype(np.uint8)
cnts,_=cv2.findContours(reste,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
ferme=np.zeros_like(reste); cv2.fillPoly(ferme,[cv2.convexHull(np.vstack([c for c in cnts if cv2.contourArea(c)>500]))],1)
trou=(ferme>0)&(enleve>0)
# on remplit sur fond uni (couleur du fond de l'affiche n'importe pas : on garde l'alpha du mur)
rgb=obj[...,:3].copy(); rgb[obj[...,3]<20]=255
src=cv2.cvtColor(rgb.astype(np.uint8),cv2.COLOR_RGB2Lab)
mur=(obj[...,3]>200)&~trou; masque=mur.astype(np.uint8)*255; rgb[~mur]=[40,36,36]
out=np.zeros_like(src)
cv2.xphoto.inpaint(src, masque, out, cv2.xphoto.INPAINT_SHIFTMAP)
res=cv2.cvtColor(out,cv2.COLOR_Lab2RGB)
fin=obj.copy(); fin[...,:3]=np.where(trou[...,None],res,obj[...,:3]); fin[...,3]=np.where(trou,255,obj[...,3])
Image.fromarray(fin.astype(np.uint8)).save(sys.argv[1])
print('trou px', trou.sum())
