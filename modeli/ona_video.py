#!/usr/bin/env python3
"""Rindërtim nga videot ONA të miratuara. NUK është kodi burimor historik.
Kërkon Python 3, Pillow, FFmpeg/FFprobe dhe Liberation Sans Bold/Bold Italic.
Vetëm render lokal; nuk publikon. Përdor vetëm pamje të verifikuara/me të drejta.
"""
import argparse, io, json, math, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W,H,FPS,CPS=1080,1920,30,30
HERE=Path(__file__).resolve().parent
def run(args): subprocess.run(args,check=True)
def probe(p):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(p)]))
def get_font(name,size,provided):
    path=provided
    if not path:
        path=subprocess.check_output(['fc-match','-f','%{file}',name],text=True).strip()
    return ImageFont.truetype(path,size)
def wrap(txt,font,width=860):
    lines=[]
    for para in txt.splitlines():
        current=''
        for word in para.split():
            test=(current+' '+word).strip()
            if font.getlength(test)<=width: current=test
            else:
                if not current: raise ValueError('Fjala nuk futet te titulli')
                lines.append(current); current=word
        if current: lines.append(current)
    if not 1<=len(lines)<=4 or any(font.getlength(l)>width for l in lines):
        raise ValueError('Titulli duhet shkurtuar në maksimum 4 rreshta')
    return lines
def pick_logo(src,start,duration):
    # Logoja e bardhë mbi sfond të errët, e kuqe mbi sfond të çelët (sipas kontrastit mesatar në këndin e logos).
    lum=[]
    for k in range(6):
        raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(start+duration*(k+0.5)/6),'-i',str(src),'-frames:v','1','-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,crop=168:112:36:93,scale=16:16,format=gray','-f','rawvideo','-'])
        lum+=[(v/255)**2.2 for v in raw]
    return 'kuqe' if lum and sum(lum)/len(lum)>0.33 else 'bardhe'
def alpha(y):
    # Gradenti i lokalizuar: vlerësim nga një kuadër EESC, jo vlerat e kodit origjinal.
    if y<=1100 or y>=1720: return 0
    if y<1230: return round(0.65*255*(y-1100)/130)
    if y<=1555: return round(0.65*255)
    return round(0.65*255*(1720-y)/165)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path)
    p.add_argument('--category',required=True)
    p.add_argument('--headline',required=True,help='Përdor ndarje rreshtash me \\n nëse nevojitet.')
    p.add_argument('--intro',default='',help='Titulli i shkurtër i hapjes; 1.5 sekonda')
    p.add_argument('--label',default='',help='PAMJE ARKIVORE / ARCHIVE FOOTAGE kur është e saktë')
    p.add_argument('--start',type=float,default=0)
    p.add_argument('--duration',type=float,default=8.67,help='Kohëzgjatja e lajmit pa slash-in')
    p.add_argument('--hold',type=float,default=2.5,help='Min. sekonda titulli i plotë; udhëzim i ri')
    p.add_argument('--outro',type=Path,default=HERE/'10101.mp4')
    p.add_argument('--font-bold',default=str(HERE/'fontet'/'LiberationSans-Bold.ttf') if (HERE/'fontet'/'LiberationSans-Bold.ttf').exists() else None);p.add_argument('--font-italic',default=str(HERE/'fontet'/'LiberationSans-BoldItalic.ttf') if (HERE/'fontet'/'LiberationSans-BoldItalic.ttf').exists() else None);p.add_argument('--font-regular',default=str(HERE/'fontet'/'LiberationSans-Regular.ttf') if (HERE/'fontet'/'LiberationSans-Regular.ttf').exists() else None)
    p.add_argument('--logo',choices=['auto','bardhe','kuqe'],default='auto',help='Ngjyra e logos; auto zgjedh sipas sfondit')
    p.add_argument('--keep-audio',action='store_true',help='Vetëm audio e burimit me të drejta/kur ka rëndësi')
    p.add_argument('--source-verified',action='store_true')
    a=p.parse_args()
    if not a.source_verified: p.error('Konfirmo burimin dhe të drejtat me --source-verified')
    if a.start<0 or a.duration<=0 or a.hold<0: p.error('Kohë të pavlefshme')
    if a.output.exists(): p.error('Dalja ekziston; zgjidh emër tjetër për të mos mbishkruar')
    if not a.input.is_file() or not a.outro.is_file():p.error('Mungon videoja hyrëse ose 10101.mp4')
    bold=get_font('Liberation Sans:style=Bold',52,a.font_bold)
    category=get_font('Liberation Sans:style=Bold',50,a.font_bold)
    intro=get_font('Liberation Sans:style=Regular',48,a.font_regular)
    label=get_font('Liberation Sans:style=Bold',28,a.font_bold)
    brand=get_font('Liberation Sans:style=Bold Italic',35,a.font_italic)
    lines=wrap(a.headline.replace('\\n','\n'),bold)
    length=sum(map(len,lines))+len(lines)-1
    frames=round(a.duration*FPS); duration=frames/FPS
    delay=0.2
    if delay+length/CPS+a.hold>duration:p.error('Zgjat videon ose shkurto titullin')
    meta=probe(a.input); available=float(meta['format']['duration'])
    if a.start+duration>available+0.02:p.error('Klipi burimor është shumë i shkurtër')
    src_audio=a.keep_audio and any(x['codec_type']=='audio' for x in meta['streams'])
    base=Image.new('RGBA',(W,H),(0,0,0,0))
    dr=ImageDraw.Draw(base)
    for y in range(1100,1721):dr.line((0,y,W-1,y),fill=(0,0,0,alpha(y)))
    logo_color=pick_logo(a.input,a.start,duration) if a.logo=='auto' else a.logo
    logo=Image.open(HERE/'logo'/f'ona-logo-{logo_color}.png').convert('RGBA')
    logo=logo.resize((168,round(168*logo.height/logo.width)),Image.LANCZOS)
    base.alpha_composite(logo,(36,93))
    dr.rectangle((651,93,1011,183),fill='#FCFCFC')
    cat=a.category.upper()
    if category.getlength(cat)>340:p.error('Kategoria shumë e gjatë')
    dr.text((831,138),cat,font=category,anchor='mm',fill='#454545')
    if a.label:
        width=round(label.getlength(a.label))+28
        if width>770:p.error('Etiketa shumë e gjatë')
        dr.rectangle((1011-width,196,1011,241),fill=(17,25,39,255))
        dr.text((1025-width,218),a.label,font=label,anchor='lm',fill='white')
    dr.rectangle((60,1230,76,1519),fill='#8C0609')
    dr.text((110,1574),'OPEN NEWS ALBANIA',font=brand,anchor='lm',fill='#FCFCFC',stroke_width=3,stroke_fill='#8C0609')
    def overlay(n,show_intro):
        im=base.copy(); d=ImageDraw.Draw(im); remaining=n
        if a.intro and show_intro:
            if intro.getlength(a.intro.upper())>816:raise ValueError('Titulli hyrës shumë i gjatë')
            d.rectangle((0,0,835,74),fill='#FCFCFC')
            d.text((418,37),a.intro.upper(),font=intro,anchor='mm',fill='#111111')
        for i,line in enumerate(lines):
            if remaining<=0:break
            part=line[:remaining]
            d.text((110,1235+i*65),part,font=bold,anchor='lt',fill='#FCFCFC',stroke_width=1,stroke_fill=(25,25,25,230))
            remaining-=len(line)+1
        b=io.BytesIO();im.save(b,format='PNG',compress_level=2);return b.getvalue()
    common=['-c:v','libx264','-preset','slow','-crf','15','-profile:v','high','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-ar','48000','-ac','2']
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); body=td/'body.mp4'; outro=td/'outro.mp4'
        cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(a.start),'-i',str(a.input),'-f','image2pipe','-framerate','30','-vcodec','png','-i','pipe:0']
        if not src_audio:cmd+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
        cmd+=['-filter_complex','[0:v]scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920,setsar=1,fps=30[v];[v][1:v]overlay=0:0:shortest=1[out]','-map','[out]','-map','0:a:0' if src_audio else '2:a:0','-t',str(duration),*common,str(body)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            last=-1; png=b''
            for frame in range(frames):
                n=max(0,min(length,math.floor((frame/FPS-delay)*CPS+1e-6)))
                key=(n,frame<45)
                if key!=last:png=overlay(*key);last=key
                proc.stdin.write(png)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg body failed')
        except BaseException:
            proc.kill();proc.wait();raise
        om=probe(a.outro); oa=any(x['codec_type']=='audio' for x in om['streams'])
        oc=['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(a.outro)]
        if not oa:oc+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-shortest']
        oc+=['-vf','scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30','-map','0:v:0','-map','0:a:0' if oa else '1:a:0',*common,str(outro)]
        run(oc)
        # Re-encode concat: uniform frame rate, no timestamp gap.
        run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(body),'-i',str(outro),'-filter_complex','[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]','-map','[v]','-map','[a]',*common,'-movflags','+faststart',str(a.output)])
    print(json.dumps({'output':str(a.output),'profile':'Rindërtim, jo burimi origjinal','lines':lines,'logo':logo_color,'body_seconds':duration,'typewriter_cps':CPS},ensure_ascii=False))
if __name__=='__main__':main()
