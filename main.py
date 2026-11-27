import sys,json,subprocess,threading,os
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QUrl,Signal,QObject
from PySide6.QtGui import QPixmap,QImage,QColor
from PySide6.QtWidgets import *
from PySide6.QtMultimedia import QMediaPlayer,QAudioOutput
from engine import *
class Bus(QObject):
 done=Signal(object); error=Signal(str); progress=Signal(str)
class Window(QMainWindow):
 def __init__(self):
  super().__init__();self.setWindowTitle('SONO Visualizer — Beta');self.resize(1150,850);self.a=None;self.colors=None;self.bus=Bus();self.bus.done.connect(self.done);self.bus.error.connect(self.fail);self.bus.progress.connect(lambda msg:self.statusBar().showMessage(msg));self.player=QMediaPlayer();self.output=QAudioOutput();self.player.setAudioOutput(self.output);self.output.setVolume(.7);self.timer=QTimer();self.timer.timeout.connect(self.tick);self.timer.start(50);self.busy=False;self.last=None
  root=QWidget();self.setCentralWidget(root);main=QHBoxLayout(root);scroll=QScrollArea();scroll.setWidgetResizable(True);scroll.setFixedWidth(330);main.addWidget(scroll);side=QWidget();scroll.setWidget(side);s=QVBoxLayout(side);s.addWidget(QLabel('S O N O  /  STUDIO'))
  def btn(label,fn):
   b=QPushButton(label);b.clicked.connect(fn);s.addWidget(b);return b
  def combo(label,items):
   s.addWidget(QLabel(label));c=QComboBox();c.addItems(items);s.addWidget(c);c.currentTextChanged.connect(self.invalidate);return c
  btn('Open audio (MP3 / WAV / FLAC / …)',self.open);btn('Import MIDI',self.midi);btn('AI transcription (Basic Pitch)',lambda:self.analyze('transcribe'));btn('Measure F0 / formants (Praat)',lambda:self.analyze('phonetics'));self.theme=combo('Theme',list(THEMES));self.theme.setCurrentText('Specimen');btn('Custom palette',self.palette);self.preset=combo('Preset',list(PRESETS));self.preset.currentTextChanged.connect(self.apply_preset);self.layout=combo('Layout',['Dashboard','Grid','Focus','Stack']);self.checks={}
  for m in MODULES:
   c=QCheckBox(m);c.setChecked(m in MODULES[:5]);s.addWidget(c);c.toggled.connect(self.invalidate);self.checks[m]=c
  self.ratio=combo('Aspect ratio',['9:16','16:9','1:1']);self.res=combo('Resolution (short edge)',['720','1080','1440','2160']);self.res.setCurrentText('1080');self.fps=combo('FPS',['24','30','60']);self.fps.setCurrentText('60');self.start=QDoubleSpinBox();self.end=QDoubleSpinBox()
  for label,c in [('Export start (s)',self.start),('Export end (s)',self.end)]:s.addWidget(QLabel(label));c.setRange(0,100000);s.addWidget(c)
  btn('Save preset JSON',self.save);btn('Load preset JSON',self.load);btn('Export MP4',self.export);s.addStretch();right=QVBoxLayout();main.addLayout(right,1);self.preview=QLabel('Open an audio file to begin');self.preview.setAlignment(Qt.AlignCenter);self.preview.setMinimumSize(250,300);right.addWidget(self.preview,1);self.seek=QSlider(Qt.Horizontal);right.addWidget(self.seek);self.seek.sliderMoved.connect(self.player.setPosition);controls=QHBoxLayout();right.addLayout(controls);play=QPushButton('Play / Pause');play.clicked.connect(self.play);controls.addWidget(play);stop=QPushButton('Stop');stop.clicked.connect(self.player.stop);controls.addWidget(stop);self.info=QLabel('Ready');controls.addWidget(self.info);self.statusBar().showMessage('Local processing • no upload')
 def invalidate(self,*_):self.last=None
 def modules(self):return [m for m,c in self.checks.items() if c.isChecked()] or ['Waveform']
 def apply_preset(self,p):
  for m,c in self.checks.items():c.setChecked(m in PRESETS[p])
 def job(self,fn):
  if self.busy:return
  self.busy=True;self.statusBar().showMessage('Working…')
  def run():
   try:self.bus.done.emit(fn())
   except Exception as e:self.bus.error.emit(str(e))
  threading.Thread(target=run,daemon=True).start()
 def fail(self,msg):self.busy=False;self.statusBar().showMessage('Error');QMessageBox.warning(self,'SONO',msg)
 def done(self,result):
  self.busy=False;self.invalidate();self.statusBar().showMessage('Ready')
  if isinstance(result,Audio):
   self.a=result;self.player.setSource(QUrl.fromLocalFile(result.path));self.seek.setRange(0,int(result.duration*1000));self.start.setValue(0);self.end.setValue(result.duration)
  elif isinstance(result,str):QMessageBox.information(self,'SONO',result)
 def open(self):
  p,_=QFileDialog.getOpenFileName(self,'Open audio','','Audio (*.mp3 *.wav *.flac *.m4a *.ogg *.aac *.aiff);;All files (*)')
  if p:self.player.stop();self.job(lambda:Audio(p))
 def analyze(self,kind):
  if self.a:self.player.pause();self.job(lambda:(getattr(self.a,kind)(), 'Analysis complete')[1])
 def midi(self):
  if not self.a:return
  p,_=QFileDialog.getOpenFileName(self,'MIDI','','MIDI (*.mid *.midi)')
  if p:self.job(lambda:(self.a.midi(p),'MIDI loaded (assumes audio alignment)')[1])
 def play(self):
  if not self.a:return
  if self.player.playbackState()==QMediaPlayer.PlaybackState.PlayingState:self.player.pause()
  else:self.player.play()
 def palette(self):
  colors=[]
  for label,default in zip(['Background','Foreground','Accent'],THEMES[self.theme.currentText()]):
   c=QColorDialog.getColor(QColor(default),self,label)
   if not c.isValid():return
   colors.append(c.name())
  self.colors=colors;self.invalidate()
 def settings(self):return dict(theme=self.theme.currentText(),modules=self.modules(),layout=self.layout.currentText(),colors=self.colors)
 def size_for(self,n):
  return {'9:16':(n,round(n*16/9/2)*2),'16:9':(round(n*16/9/2)*2,n),'1:1':(n,n)}[self.ratio.currentText()]
 def tick(self):
  if not self.a or self.busy:return
  t=self.player.position()/1000;self.seek.setValue(int(t*1000));self.info.setText(f'{t:.2f} / {self.a.duration:.2f} s');key=(t,self.preview.width(),self.preview.height())
  if key==self.last:return
  self.last=key;w,h=self.size_for(400);im=render(self.a,t,w,h,**self.settings());q=QImage(im.tobytes(),w,h,w*3,QImage.Format.Format_RGB888).copy();self.preview.setPixmap(QPixmap.fromImage(q).scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
 def save(self):
  p,_=QFileDialog.getSaveFileName(self,'Save preset','preset.json','JSON (*.json)')
  if p:Path(p).write_text(json.dumps({**self.settings(),'ratio':self.ratio.currentText(),'resolution':self.res.currentText(),'fps':self.fps.currentText()},indent=2))
 def load(self):
  p,_=QFileDialog.getOpenFileName(self,'Load preset','','JSON (*.json)')
  if p:
   try:
    v=json.loads(Path(p).read_text());self.theme.setCurrentText(v['theme']);self.layout.setCurrentText(v['layout']);self.colors=v.get('colors');self.ratio.setCurrentText(v.get('ratio','9:16'));self.res.setCurrentText(v.get('resolution','1080'));self.fps.setCurrentText(v.get('fps','60'))
    for m,c in self.checks.items():c.setChecked(m in v['modules'])
    self.invalidate()
   except Exception as e:self.fail(str(e))
 def export(self):
  if not self.a:return
  start,end=self.start.value(),min(self.end.value(),self.a.duration)
  if end<=start:return self.fail('End must be after start')
  p,_=QFileDialog.getSaveFileName(self,'Export video','sono.mp4','MP4 (*.mp4)')
  if not p:return
  if not p.lower().endswith('.mp4'):p+='.mp4'
  self.player.pause();a=self.a;settings=self.settings();w,h=self.size_for(int(self.res.currentText()));fps=int(self.fps.currentText());count=max(1,int((end-start)*fps));exe=imageio_ffmpeg.get_ffmpeg_exe()
  def work():
   cmd=[exe,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-ss',str(start),'-i',a.path,'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-shortest',p];proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
   try:
    for k in range(count):
     proc.stdin.write(render(a,start+k/fps,w,h,**settings).tobytes())
     if k%max(1,fps)==0:self.bus.progress.emit(f'Exporting {k/count:.0%}')
    proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('FFmpeg export failed')
   finally:
    if proc.poll() is None:proc.kill();proc.wait()
   return f'Exported: {p}'
  self.job(work)
if __name__=='__main__':
 app=QApplication(sys.argv);win=Window();win.show();sys.exit(app.exec())
