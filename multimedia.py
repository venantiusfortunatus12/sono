"""Local media compositing; no network or protected-stream extraction."""
import threading
import numpy as np
from PIL import Image, ImageOps, ImageEnhance, ImageChops
from pathlib import Path
_tls=threading.local()
EFFECTS=['Clean','Glitch','RGB Split','Pixel Sorting','Mosaic','Datamosh Style','Film Grain','Duotone','Strobe','Audio Zoom']
def frame(path,t,size):
    if not path:return None
    if not Path(path).is_file():raise ValueError('Media file no longer exists')
    try:
        with Image.open(path) as im:
            if getattr(im,'is_animated',False):
                durations=[]
                for i in range(im.n_frames):
                    im.seek(i);durations.append(max(10,im.info.get('duration',100)))
                i=int(np.searchsorted(np.cumsum(durations),t*1000%sum(durations),side='right'));im.seek(i)
            return ImageOps.fit(im.convert('RGB'),size)
    except (OSError,ValueError):pass
    import cv2
    if getattr(_tls,'path',None)!=path:
        if getattr(_tls,'cap',None) is not None:_tls.cap.release()
        _tls.cap=cv2.VideoCapture(path);_tls.path=path;_tls.index=-2
    cap=_tls.cap; fps=cap.get(cv2.CAP_PROP_FPS);count=int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or fps<=0 or count<=0:raise ValueError('Cannot decode media')
    i=int(max(0,t)*fps)%count
    if i!=_tls.index:
        if i!=_tls.index+1:cap.set(cv2.CAP_PROP_POS_FRAMES,i)
        ok,bgr=cap.read()
        if not ok:raise ValueError('Cannot read video frame')
        _tls.image=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB));_tls.index=i
    return ImageOps.fit(_tls.image,size)
def effect(im,name,strength,energy,t,accent,beat=0):
    v=float(np.clip(strength*energy,0,1)); w,h=im.size
    if name=='Clean' or v<.001:return im
    rng=np.random.default_rng(int(t*30)+42); a=np.array(im)
    if name in ('Glitch','Datamosh Style'):
        for _ in range(int(4+v*18)):
            y=int(rng.integers(h)); dy=max(1,int(h*.08*v));a[y:y+dy]=np.roll(a[y:y+dy],int(rng.uniform(-1,1)*w*.2*v),axis=1)
    elif name=='RGB Split':
        dx=int(w*.025*v);a[:,:,0]=np.roll(a[:,:,0],dx,axis=1);a[:,:,2]=np.roll(a[:,:,2],-dx,axis=1)
    elif name=='Pixel Sorting':
        for y in range(0,h,max(1,h//120)):
            x=int(rng.integers(max(1,w//2)));end=min(w,x+max(1,int(w*v*.5))); band=a[y:y+max(1,h//120),x:end];a[y:y+max(1,h//120),x:end]=np.take_along_axis(band,np.argsort(band.mean(2),axis=1)[:,:,None],axis=1)
    elif name=='Mosaic':
        k=max(1,int(1+v*25));return im.resize((max(1,w//k),max(1,h//k))).resize((w,h),Image.Resampling.NEAREST)
    elif name=='Film Grain':a=np.clip(a.astype(float)+rng.normal(0,20*v,(h,w,1)),0,255).astype('uint8')
    elif name=='Duotone':return Image.blend(im,ImageOps.colorize(ImageOps.grayscale(im),'#101824',accent),v)
    elif name=='Strobe':return ImageEnhance.Brightness(im).enhance(1+min(.25,v*.25)*beat)
    elif name=='Audio Zoom':
        dx=int(w*.12*v);dy=int(h*.12*v);return im.crop((dx,dy,w-dx,h-dy)).resize((w,h),Image.Resampling.BICUBIC)
    return Image.fromarray(a)
