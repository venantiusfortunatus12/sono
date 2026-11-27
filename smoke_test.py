import tempfile
from pathlib import Path
from scipy.io.wavfile import write
from engine import *
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'test.wav'; t=np.arange(SR*3)/SR
 write(p,SR,(.25*np.sin(2*np.pi*440*t)+.15*np.sin(2*np.pi*660*t)).astype('float32'))
 a=Audio(p)
 for theme in THEMES:
  for module in MODULES:
   assert render(a,1,400,710,theme,[module]).size==(400,710)
 print(f'{len(THEMES)*len(MODULES)} combinations passed')
