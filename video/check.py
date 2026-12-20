"""Decode both outputs. Check their timing, compare frames to source, save review stills."""
from pathlib import Path
import numpy as np
import subprocess as sp
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import render_video as movie

def info(p):
    data=sp.check_output(['ffprobe','-v','error','-print_format','json','-show_format','-show_streams',str(p)])
    return json.loads(data)
def check(loop):
    target=Path('loop.mp4' if loop else 'teapot-effect.mp4')
    meta=info(target)
    stream=meta['streams'][0]
    nf=90 if loop else 990
    assert (stream['width'],stream['height'])==(1920,1080)
    assert (stream['codec_name'],stream['pix_fmt'])==('h264','yuv420p')
    assert stream['avg_frame_rate']=='30/1' and int(stream['nb_frames'])==nf
    assert abs(float(meta['format']['duration'])-nf/30)<.005
    if not loop:
        assert meta['streams'][1]['codec_name']=='aac'
        assert abs(float(meta['streams'][1]['duration'])-33)<.04
    print(target,nf,'frames',meta['format']['duration'],'seconds',target.stat().st_size,'bytes')
    sample=[0,44,89] if loop else [0,15,45,69,90,150,186,260,345,360,400,510,540,612,648,724,770,798,870,939,945,989]
    query='+'.join(f'eq(n\\,{i})' for i in sample)
    cmd=['ffmpeg','-v','error','-xerror','-i',str(target),'-vf','select='+query,
         '-fps_mode','passthrough','-pix_fmt','bgra','-f','rawvideo','-']
    with sp.Popen(cmd,stdout=sp.PIPE) as pipe:
        for i in sample:
            b=pipe.stdout.read(1920*1080*4)
            assert len(b)==1920*1080*4
            pix=np.frombuffer(b,dtype=np.uint8).reshape((1080,1920,4))
            name=('short' if loop else 'check')+str(i)
            movie.sk.Image.fromarray(pix,colorType=movie.sk.kBGRA_8888_ColorType).save(
                str(movie.work/(name+'.png')),movie.sk.kPNG)
            orig=movie.frame(i,loop).toarray()
            # Lossy H.264 4:2:0 changes individual pixels and antialiased edges.
            mae=np.abs(pix[:,:,:3].astype('i2')-orig[:,:,:3]).mean()
            print(name,'mean channel error',round(mae,3),flush=True)
            assert mae<5
        assert not pipe.stdout.read(1)
        assert not pipe.wait()
if __name__=='__main__':
    check(False);check(True)
    poster=info('preview.jpg')['streams'][0]
    assert (poster['width'],poster['height'])==(1920,1080)
    print('PASS')


