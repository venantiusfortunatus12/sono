import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import stft, find_peaks
import subprocess, imageio_ffmpeg
THEMES={'Monochrome':('#e2e7e5','#202827','#788784'),'Specimen':('#e0e8e5','#263437','#22a6bb'),'CRT Terminal':('#09150e','#9affae','#39c85b'),'Ethereal':('#edf3fc','#586b9b','#9ebbe3'),'Industrial':('#1c1c1c','#eeeeee','#f58b36'),'Laboratory':('#f2ead8','#514336','#aa6d52')}
MODULES=['Specimen','Piano Roll','Fountain','Orbit','Glyph','Highway','Waveform','Spectrogram','Oscilloscope','Chroma','Harmonics','Lissajous','Galaxy','Waterfall','Phonetics']
PRESETS={'Specimen dashboard':MODULES[:5],'Rhythm dashboard':['Highway','Piano Roll','Glyph','Orbit'],'Acoustic laboratory':['Waveform','Spectrogram','Phonetics','Harmonics'],'Particle field':['Galaxy','Fountain','Lissajous']}
THEMES.update({'ORBIT':('#edf1f0','#18252e','#426ea3'),'CINEMA':('#17191e','#f2e9db','#c2a479'),'BRUTALISM':('#f5f3ed','#111111','#e34c25'),'CYBER ARCHIVE':('#101b30','#d1e6ff','#679bff')})
MODULES += ['Media','Signal Matrix']
PRESETS.update({'ORBIT multimedia':['Media','Spectrogram','Harmonics','Piano Roll','Signal Matrix','Orbit'],'Cinema':['Media','Waveform','Piano Roll'],'Cyber archive':['Media','Signal Matrix','Spectrogram','Orbit']})
SR=22050
class Audio:
 def __init__(self,path):
  self.path=str(path); raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',self.path,'-f','f32le','-ac','2','-ar',str(SR),'-']); self.stereo=np.frombuffer(raw,np.float32).reshape(-1,2).copy(); self.y=self.stereo.mean(1); self.duration=len(self.y)/SR
  if self.duration<.1: raise ValueError('Audio too short')
  f,t,z=stft(self.y,SR,nperseg=min(2048,len(self.y)),noverlap=min(1536,len(self.y)//2)); self.f=f; self.t=t; self.s=abs(z); self.db=20*np.log10(self.s+1e-8); self.hop=float(t[1]-t[0]); self.energy=np.sqrt((self.s**2).sum(0)); flux=np.maximum(0,np.diff(self.s,axis=1,prepend=self.s[:,:1])).sum(0); self.onsets=t[find_peaks(flux,distance=max(1,int(.12/self.hop)),prominence=max(1e-7,np.std(flux)))[0]]
  ac=np.correlate(flux[:min(len(flux),6000)]-np.mean(flux[:min(len(flux),6000)]),flux[:min(len(flux),6000)]-np.mean(flux[:min(len(flux),6000)]),'full'); ac=ac[len(ac)//2:]; lo=max(1,int(60/180/self.hop)); hi=min(len(ac),int(60/60/self.hop)+1); self.bpm=60/((lo+np.argmax(ac[lo:hi]))*self.hop) if hi>lo else 120
  self.notes=[]; self.chroma=np.zeros((12,len(t))); self.pitch=np.zeros(len(t)); self.note_source='Spectral peak estimate'; self.formants=np.zeros((2,len(t)))
  for i in range(len(t)):
   peaks=find_peaks(self.s[:,i])[0]; peaks=peaks[(f[peaks]>=65)&(f[peaks]<=2500)]; peaks=sorted(peaks,key=lambda p:self.s[p,i],reverse=True)[:5];
   for p in peaks:
    if self.s[p,i]<max(self.s[:,i].max()*.15,1e-5): continue
    n=int(round(69+12*np.log2(f[p]/440))); self.notes.append((float(t[i]),float(t[i]+self.hop),n,float(self.s[p,i]))); self.chroma[n%12,i]+=self.s[p,i]
   if peaks:self.pitch[i]=f[peaks[0]]
  self.notes=self.merge(self.notes); self.notes=np.array(self.notes,dtype=float).reshape(-1,4)
 @staticmethod
 def merge(notes):
  out=[]; active={}
  for a,b,n,v in notes:
   if n in active and a<=active[n][1]+.0001: active[n][1]=b; active[n][3]=max(v,active[n][3])
   else:
    if n in active:out.append(active[n])
    active[n]=[a,b,n,v]
  return sorted(out+list(active.values()))
 def transcribe(self):
  from basic_pitch.inference import predict
  _,_,events=predict(self.path); self.notes=np.array([e[:4] for e in events],float).reshape(-1,4); self.note_source='Basic Pitch'
 def midi(self,path):
  import pretty_midi
  m=pretty_midi.PrettyMIDI(path); self.notes=np.array([(n.start,n.end,n.pitch,n.velocity/127) for ins in m.instruments if not ins.is_drum for n in ins.notes],float).reshape(-1,4); self.note_source='Imported MIDI'
 def phonetics(self):
  import parselmouth
  snd=parselmouth.Sound(self.y,SR); p=snd.to_pitch(); vals=p.selected_array['frequency']; self.pitch=np.interp(self.t,p.xs(),vals); fm=snd.to_formant_burg(); self.formants=np.array([[fm.get_value_at_time(k,float(t)) for t in self.t] for k in (1,2)])
def render(a,t,w,h,theme='Specimen',modules=None,layout='Dashboard',colors=None,antialias=2,media_path=None,effect_name="Clean",effect_strength=.5,title="",artist="",media_offset=0):
 w,h=int(w),int(h); aa=max(1,int(antialias)); im=_render(a,t,w*aa,h*aa,theme,modules,layout,colors,media_path,effect_name,effect_strength,title,artist,media_offset)
 return im.resize((w,h),Image.Resampling.LANCZOS) if aa>1 else im

def _render(a,t,w,h,theme='Specimen',modules=None,layout='Dashboard',colors=None,media_path=None,effect_name='Clean',effect_strength=.5,title='',artist='',media_offset=0):
 bg,fg,accent=colors or THEMES[theme]; im=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(im); scale=min(w,h)/720; font=ImageFont.load_default(size=max(8,int(16*scale))); small=ImageFont.load_default(size=max(7,int(12*scale))); modules=modules or MODULES[:5]; margin=int(16*scale); top=int(50*scale); bottom=int(35*scale); d.text((margin,margin),(title or 'S O N O  /  VISUALIZER')[:80],font=font,fill=fg); d.text((w-margin,margin),f'{a.bpm:.0f} BPM',anchor='ra',font=font,fill=accent)
 if layout=='Focus':modules=modules[:1]
 cols=(3 if len(modules)>8 else 2) if layout=='Grid' or (layout=='Dashboard' and len(modules)>2) else 1; rows=int(np.ceil(len(modules)/cols)); cellw=(w-margin*(cols+1))/cols; cellh=(h-top-bottom-margin*(rows-1))/rows; idx=int(np.clip(np.searchsorted(a.t,t),0,len(a.t)-1)); rng=np.random.default_rng(42); spec=a.s[:,idx]; norm=spec/(spec.max()+1e-9); phase=t*a.bpm/60; energy=float(np.clip(a.energy[idx]/(np.percentile(a.energy,95)+1e-9),0,1.5)); samples=a.stereo[max(0,int(t*SR)-1024):int(t*SR)+1024]; notes=a.notes[(a.notes[:,1]>=t-2)&(a.notes[:,0]<=t+4)]
 if layout=='Editorial' and len(modules)==6:
  # 2/3 media column, two right panels, full-width roll, two footer panels
  aw=w-2*margin; ah=h-top-bottom-3*margin; left=aw*.64; right=aw-left-margin; upper=ah*.58; mid=ah*.23; foot=ah-upper-mid
  boxes=[(margin,top,left,upper),(margin+left+margin,top,right,(upper-margin)/2),(margin+left+margin,top+(upper+margin)/2,right,(upper-margin)/2),(margin,top+upper+margin,aw,mid),(margin,top+upper+mid+2*margin,left,foot),(margin+left+margin,top+upper+mid+2*margin,right,foot)]
 else:boxes=[(margin+(j%cols)*(cellw+margin),top+(j//cols)*(cellh+margin),cellw,cellh) for j in range(len(modules))]
 for j,m in enumerate(modules):
  x,y,ww,hh=boxes[j]; X=x+ww; Y=y+hh; d.rounded_rectangle((x,y,X,Y),radius=max(1,int(8*scale)),outline=fg,width=max(1,round(scale))); d.text((x+8*scale,y+7*scale),f'{j+1:02d} {m.upper()}',font=small,fill=fg); l=x+10*scale;r=X-10*scale; u=y+25*scale;b=Y-12*scale; cw=r-l;ch=b-u; cx=(l+r)/2;cy=(u+b)/2
  if ch<8*scale or cw<8*scale:continue
  def line(pts,c=accent,width=1):
   if len(pts)>1:d.line(list(pts),fill=c,width=max(1,int(width*scale)))
  def dot(px,py,rad=2,c=accent):
   rad=max(.5,rad*scale);d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=c)
  if m=='Media':
   from multimedia import frame,effect
   tile=frame(media_path,max(0,t+media_offset),(max(1,int(cw)),max(1,int(ch)))) if media_path else None
   if tile is not None:
    beat=float(np.any(abs(a.onsets-t)<.06));tile=effect(tile,effect_name,effect_strength,energy,t,accent,beat);im.paste(tile,(int(l),int(u)))
    if title:d.text((l+8*scale,b-35*scale),title[:50],font=font,fill='white',stroke_width=max(1,int(scale)),stroke_fill='black')
    if artist:d.text((l+8*scale,b-17*scale),artist[:60],font=small,fill='white',stroke_width=max(1,int(scale)),stroke_fill='black')
   else:d.text((cx,cy),'SELECT MEDIA',anchor='mm',font=small,fill=fg)
  elif m=='Signal Matrix':
   bands=np.array_split(spec,24); vals=np.array([np.sqrt(np.mean(q*q)) for q in bands]); vals=np.clip(vals/(max(vals)+1e-9)*energy,0,1)
   for k,v in enumerate(vals):
    xx=l+(k%8)*cw/8; yy=u+(k//8)*ch/3
    d.rectangle((xx,yy,xx+cw/8*.8,yy+ch/3*.8),outline=fg,fill=accent if v>.15 else bg);d.rectangle((xx,min(yy+ch/3*.8,yy+ch/3*.8*(1-v)),xx+cw/8*.8,yy+ch/3*.8),fill=accent if v>0 else bg)
  elif m=='Piano Roll':
   for n in range(36,97,12): yy=b-(n-36)/60*ch; line([(l,yy),(r,yy)],fg); d.text((l,yy),f'C{n//12-1}',font=small,fill=fg)
   for start,end,n,v in notes:
    if 36<=n<=96:
     xx=l+np.clip((start-t+2)/6,0,1)*cw; ex=l+np.clip((end-t+2)/6,0,1)*cw; yy=b-(n-36)/60*ch; d.rectangle((xx,yy,max(xx+scale,ex),yy+max(2*scale,ch/70)),fill=accent)
   line([(l+cw/3,u),(l+cw/3,b)],fg,2)
  elif m=='Highway':
   for k in range(13):line([(cx+(k-6)*cw*.015,u),(l+k*cw/12,b)],fg)
   for start,end,n,v in notes:
    if t<=start<=t+4:
     q=1-(start-t)/4; dot(cx+((int(n)%12)-5.5)*cw/12*(.15+.85*q),u+q*ch,1+5*q)
  elif m=='Orbit':
   rad=min(cw,ch)*.38; d.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline=fg,width=max(1,round(scale))); angle=phase/4*2*np.pi-np.pi/2; line([(cx,cy),(cx+rad*np.cos(angle),cy+rad*np.sin(angle))],fg,2)
   for k in range(32): ang=k*np.pi/16; dot(cx+rad*np.cos(ang),cy+rad*np.sin(ang),2+energy*2 if k%8==0 else 1)
   d.text((cx,cy),str(int(phase//4)+1),font=font,fill=fg,anchor='mm')
  elif m in ('Fountain','Galaxy','Specimen'):
   for k in range(500):
    q=(rng.random()+t*(.2+rng.random()*.2))%1; ang=rng.random()*np.pi*2; spread=(.12+.32*q)*cw*min(1,energy+.25); px=cx+np.cos(ang)*spread; py=b-q*ch if m=='Fountain' else cy+np.sin(ang)*spread*ch/cw; dot(px,py,max(.5,.4+norm[k%len(norm)]*3),accent if k%4 else fg)
   if m=='Specimen':line([(cx,u),(cx,b)],fg); d.text((l,b-12*scale),f'ENERGY {energy:.2f}',font=small,fill=fg)
  elif m in ('Waveform','Oscilloscope','Lissajous'):
   if len(samples)>1:
    s=samples[::max(1,len(samples)//400)]; pts=[(cx+v[0]*cw*.48,cy-v[1]*ch*.48) for v in s] if m=='Lissajous' else [(l+k*cw/max(1,len(s)-1),cy-v.mean()*ch*.48) for k,v in enumerate(s)]; line(pts)
  elif m in ('Spectrogram','Waterfall'):
   start=max(0,idx-120); mat=a.db[:180,start:idx+1]; arr=np.clip((mat+75)/65,0,1); import PIL.ImageColor as C; rgb=np.array(C.getrgb(bg)); rgb2=np.array(C.getrgb(accent)); pixels=(rgb+(rgb2-rgb)*arr[::-1,:,None]).astype('uint8'); tile=Image.fromarray(pixels).resize((max(1,int(cw)),max(1,int(ch))),Image.Resampling.BICUBIC); im.paste(tile,(int(l),int(u)))
  elif m in ('Chroma','Harmonics'):
   vals=a.chroma[:,idx] if m=='Chroma' else norm[:48]; vals=vals/(max(vals)+1e-9)
   for k,v in enumerate(vals):d.rectangle((l+k*cw/len(vals),b-v*ch,l+(k+.75)*cw/len(vals),b),fill=accent)
  elif m=='Glyph':
   for start,end,n,v in notes:dot(l+np.clip((start-t+2)/6,0,1)*cw,u+(int(n)%12+.5)*ch/12,1+min(3,v*5))
  elif m=='Phonetics':
   ids=np.where((a.t>=t-2)&(a.t<=t+2))[0];
   for vals,mx,c in [(a.pitch,600,accent),(a.formants[0],3500,fg),(a.formants[1],3500,fg)]:
    pts=[(l+(a.t[k]-t+2)/4*cw,b-np.clip(vals[k]/mx,0,1)*ch) for k in ids if np.isfinite(vals[k]) and vals[k]>0]; line(pts,c)
   d.text((l,u),f'F0 / F1 / F2',font=small,fill=fg)
 d.text((margin,h-bottom+5*scale),f'{t:06.2f} / {a.duration:.2f} s  |  {a.note_source}',font=small,fill=fg); return im
