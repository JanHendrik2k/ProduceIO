import math
import subprocess
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pipeline.project import FONTS, write_json
from pipeline.speech import NarrationError, scene_narration

W, H = 720, 1280
SAMPLE_RATE = 24000
VOICE_START = 0.20
WHITE='#f4f5ff'; MUTED='#a4b3cc'; MINT='#6ff2cb'; GOLD='#ffca72'; PINK='#ff789e'; NAVY='#151f36'; LINE='#344562'; DARK='#0a1224'
@lru_cache(None)
def font(size,weight='Bold'):
 return ImageFont.truetype(str(FONTS / f'InterDisplay-{weight}.otf'), size)
def txt(d,x,y,s,size=36,color=WHITE,anchor='mm',weight='Bold'):
 d.text((x,y),s,font=font(size,weight),fill=color,anchor=anchor)
def wrap(s,maxw,size,weight='Bold'):
 lines=[]; line=''
 for w in s.split():
  c=(line+' '+w).strip()
  if font(size,weight).getlength(c)>maxw and line:lines.append(line);line=w
  else:line=c
 if line:lines.append(line)
 return lines
def rr(d,xy,fill,outline=None,width=2,r=20):d.rounded_rectangle(xy,radius=r,fill=fill,outline=outline,width=width)
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
y,x=np.mgrid[0:H,0:W];g=np.exp(-(((x-360)/460)**2+((y-580)/620)**2)*2);bg=Image.fromarray(np.uint8(np.array([8,14,29])[None,None,:]+g[:,:,None]*np.array([20,36,58])[None,None,:]));d=ImageDraw.Draw(bg)
for x in range(0,W,40):d.line((x,0,x,H),fill='#172237')
for y in range(0,H,40):d.line((0,y,W,y),fill='#172237')
def car(d,cx,cy,s=1):
 def p(x,y):return cx+x*s,cy+y*s
 rr(d,(*p(-43,-10),*p(43,19)),GOLD,r=int(7*s));d.polygon([p(-30,-10),p(-15,-29),p(17,-29),p(33,-10)],fill=GOLD);d.polygon([p(-21,-12),p(-11,-24),p(12,-24),p(22,-12)],fill='#243a50')
 for xx in [-27,27]:d.ellipse((*p(xx-9,11),*p(xx+9,29)),fill=DARK,outline=WHITE,width=2)
def goat(d,cx,cy,s=1):
 def p(x,y):return cx+x*s,cy+y*s
 d.ellipse((*p(-33,-17),*p(26,23)),fill='#dce4ec');d.ellipse((*p(4,-35),*p(38,0)),fill=WHITE);d.polygon([p(14,-31),p(8,-48),p(23,-34)],fill=GOLD);d.polygon([p(26,-34),p(32,-48),p(34,-30)],fill=GOLD);d.ellipse((*p(25,-25),*p(29,-21)),fill=DARK)
 for xx in [-19,12]:d.line((*p(xx,15),*p(xx,37)),fill=WHITE,width=max(2,int(7*s)))
 d.line((*p(-30,-3),*p(-42,-17)),fill=WHITE,width=4)
def robot(d,cx,cy,t,wow=False,s=1):
 cy+=math.sin(t*3)*3*s
 def p(x,y):return cx+x*s,cy+y*s
 d.line((*p(0,-44),*p(0,-62)),fill=MINT,width=3);d.ellipse((*p(-5,-67),*p(5,-57)),fill=GOLD);rr(d,(*p(-52,-43),*p(52,39)),NAVY,MINT,2,int(23*s));rr(d,(*p(-40,-25),*p(40,20)),'#071322',r=int(13*s))
 for xx in [-17,17]:
  if t%3.7>3.55:d.line((*p(xx-6,-3),*p(xx+6,-3)),fill=MINT,width=3)
  else:d.ellipse((*p(xx-5,-11),*p(xx+5,3)),fill=MINT)
 if wow:d.ellipse((*p(-5,8),*p(5,17)),fill=GOLD)
 else:d.arc((*p(-9,0),*p(9,14)),0,180,fill=MINT,width=2)
 rr(d,(*p(-24,43),*p(24,57)),'#273a55',r=int(8*s))
def door(d,cx,cy,num,status='closed',selected=False,opening=1):
 w=158;h=238;x=cx-w/2;y=cy-h/2;rr(d,(x-5,y-5,x+w+5,y+h+5),'#111b30',MINT if selected else LINE,3,13)
 if status=='closed':
  rr(d,(x+4,y+4,x+w-4,y+h-4),'#273753',r=9);rr(d,(x+18,y+20,x+w-18,y+h-29),'#1d2b44','#415574',2,8);txt(d,cx,y+75,str(num),60,MINT if selected else WHITE);d.ellipse((x+w-31,y+125,x+w-18,y+138),fill=GOLD)
 else:
  rr(d,(x+4,y+4,x+w-4,y+h-4),'#101a2c',r=9);(car if status=='car' else goat)(d,cx,cy+10,1.2)
  if opening<.98:d.rectangle((x+4,y+4,x+4+(w-8)*(1-opening),y+h-4),fill='#273753')
  txt(d,cx,y+35,str(num),27,MUTED);txt(d,cx,y+h-32,'CAR' if status=='car' else 'GOAT',23,GOLD if status=='car' else MUTED)
 if selected:txt(d,cx,y+h+29,'YOUR PICK',16,MINT)
def doors(d,t,states=('closed','closed','closed'),sel=0,animate=False):
 for j,cx in enumerate([154,360,566]):door(d,cx,540,j+1,states[j],sel==j+1,ease((t-.4)/1.1) if animate and states[j]!='closed' else 1)
def pill(d,x,y,s,c=MINT,w=180):rr(d,(x-w/2,y-21,x+w/2,y+21),'#142238',c,2,21);txt(d,x,y,s,18,c)
def odds(d,t,a,b):
 for j,(v,c,label) in enumerate([(a,PINK,'STAY'),(b,MINT,'SWITCH')]):
  y=432+j*178;txt(d,76,y,label,25,MUTED,'lm');txt(d,644,y,f'{v}%',66,c,'rm','ExtraBold');rr(d,(76,y+49,644,y+79),'#26334c',r=12);p=568*v/100*ease(t/1.2)
  if p>3:rr(d,(76,y+49,76+p,y+79),c,r=min(12,int(p/2)))
 txt(d,360,790,'The odds were never equal.',28,WHITE)
def hundred(d,t,collapse=False):
 n=int(98*ease((t-.55)/2.3)) if collapse else 0; count=0
 for j in range(100):
  row,col=divmod(j,10);x=65+col*60;y=355+row*45;first=j==0;survivor=j==73;elim=not(first or survivor) and count<n
  if not(first or survivor):count+=1
  fill='#162138' if elim else '#2d3c57';stroke='#202c40' if elim else LINE
  if first:stroke=GOLD;fill='#614e35'
  if survivor and collapse:stroke=MINT;fill='#205448'
  rr(d,(x,y,x+45,y+32),fill,stroke,2,5);txt(d,x+22,y+16,'×' if elim else str(j+1),15,'#51617a' if elim else GOLD if first else MINT if survivor and collapse else WHITE)
 txt(d,360,842,f'{n} doors opened' if collapse else '100 equally likely locations',28,MINT if collapse else WHITE)
def decode_voice(episode, mp3, tempo=1.0):
    result = episode.run(
        'ffmpeg', '-v', 'error', '-xerror', '-f', 'mp3', '-i', 'pipe:0',
        '-af', f'atempo={tempo:.7f},highpass=f=70',
        '-ar', str(SAMPLE_RATE), '-ac', '1', '-f', 'f32le', 'pipe:1',
        input=mp3, stdout=subprocess.PIPE,
    )
    return np.frombuffer(result.stdout, dtype='<f4')


def write_wav(path, samples):
    with wave.open(str(path), 'wb') as file:
        file.setparams((1, 2, SAMPLE_RATE, 0, 'NONE', 'not compressed'))
        file.writeframes((samples * 32767).astype('<i2').tobytes())


def audio(episode, *, cached_only):
    scenes = episode.spec['scenes']
    segment = episode.spec['sceneSeconds']
    voice_target = segment - VOICE_START - 0.16
    speech = episode.work / 'speech'
    clips = []
    scene_captions = []
    timings = []
    voice_offset = round(VOICE_START * SAMPLE_RATE)
    for index in range(len(scenes)):
        mp3, caption_cues, cached = scene_narration(
            scenes, index, episode.voice, speech / 'cache', cached_only=cached_only,
        )
        samples = decode_voice(episode, mp3)
        source_duration = len(samples) / SAMPLE_RATE
        if not samples.size or caption_cues[-1][0] >= source_duration:
            raise NarrationError(f'Scene {index + 1} has invalid audio or caption timing.')

        tempo = max(1.0, source_duration / voice_target)
        if tempo > 1.0:
            samples = decode_voice(episode, mp3, tempo)
        duration = len(samples) / SAMPLE_RATE
        end = voice_offset + len(samples)
        if end > segment * SAMPLE_RATE:
            raise NarrationError(f'Scene {index + 1} narration exceeds its time slot.')

        peak = np.max(np.abs(samples))
        rms = np.sqrt(np.mean(samples ** 2))
        if not np.isfinite(rms) or rms < 0.001:
            raise NarrationError(f'Scene {index + 1} narration is silent or invalid.')
        samples = samples * min(0.10 / rms, 0.80 / peak)
        write_wav(speech / f'voice_{index + 1:02}.wav', samples)
        block = np.zeros(segment * SAMPLE_RATE, dtype=np.float32)
        block[voice_offset:end] = samples
        clips.append(block)

        # Retiming affects both the speech and its caption cues.
        time_scale = duration / source_duration
        cues = [(VOICE_START + time * time_scale, line) for time, line in caption_cues]
        cues[0] = (0.0, cues[0][1])
        scene_captions.append(cues)
        timings.append({'scene': index + 1, 'voice_duration': duration, 'captions': cues})
        print(f'Narration {index + 1:02}: {duration:.2f}s ({"cached" if cached else "ElevenLabs"})', flush=True)

    voice = np.concatenate(clips)
    time = np.arange(len(voice)) / SAMPLE_RATE
    bed = (
        np.sin(2 * np.pi * 110 * time)
        + 0.4 * np.sin(2 * np.pi * 164.81 * time)
        + 0.25 * np.sin(2 * np.pi * 220 * time)
    ) * 0.012 * (0.65 + 0.35 * np.sin(2 * np.pi * 0.14 * time))
    cue_length = round(0.37 * SAMPLE_RATE)
    cue_time = np.arange(cue_length) / SAMPLE_RATE
    for index in range(len(scenes)):
        offset = index * segment * SAMPLE_RATE
        frequency = 659.25 if index in (6, 13) else 440
        bed[offset:offset + cue_length] += (
            0.035 * np.sin(2 * np.pi * frequency * cue_time) * np.exp(-cue_time * 13)
        )
    write_wav(speech / 'soundtrack.wav', np.clip(voice * 0.83 + bed, -0.98, 0.98))
    write_json(episode.work / 'timeline' / 'timings.json', timings)
    return scene_captions


def frame(scene,i,t,captions,segment):
 heading,sub,_,k=scene;im=bg.copy();d=ImageDraw.Draw(im)
 txt(d,44,55,'NOVA / THE CURIOSITY LAB',20,MINT,'lm','SemiBold');txt(d,676,55,f'{i+1:02} / 15',19,MUTED,'rm','Medium')
 for j in range(15):
  x=44+j*42.5;rr(d,(x,87,x+36,91),MINT if j<i else '#33415c',r=2)
  if j==i and t>0:rr(d,(x,87,x+36*t/segment,91),MINT,r=2)
 yy=163+int((1-ease(t/.4))*15);lines=wrap(heading,630,53,'ExtraBold')
 for j,l in enumerate(lines):txt(d,360,yy+j*58,l,53,WHITE,weight='ExtraBold')
 txt(d,360,yy+len(lines)*58+8,sub,24,MUTED,weight='Medium')
 if k=='hook':doors(d,t);pill(d,360,750,'ONE CHOICE CHANGES EVERYTHING',GOLD,460)
 elif k=='pick':
  doors(d,t);car(d,275,759,.65);goat(d,365,759,.65);goat(d,455,759,.65);txt(d,360,830,'Which one would you choose?',25,MUTED)
 elif k=='choose':doors(d,t,sel=1);txt(d,360,774,'1 / 3',74,MINT,weight='ExtraBold');txt(d,360,837,'before the host acts',24,MUTED)
 elif k=='reveal':doors(d,t,('closed','goat','closed'),1,True);pill(d,360,777,'NOT A RANDOM REVEAL',GOLD,340)
 elif k=='decision':
  doors(d,t,('closed','goat','closed'),1);pill(d,154,770,'STAY',PINK,150);pill(d,566,770,'SWITCH',MINT,150);txt(d,360,775,'OR',28,MUTED)
  if t>3.5:txt(d,360,845,'Make your choice.',30,GOLD)
 elif k=='coin':
  for cx in [210,510]:d.ellipse((cx-105,410,cx+105,620),fill=NAVY,outline=LINE,width=3);txt(d,cx,515,'50%',61,WHITE,weight='ExtraBold')
  txt(d,360,701,'≠',75,GOLD);txt(d,360,790,'The host had information.',27,MUTED)
 elif k=='odds':odds(d,t,33,67)
 elif k.startswith('case'):
  a=int(k[-1]);doors(d,t,tuple('car' if j==a else 'goat' for j in range(1,4)),1,True);host=2 if a in (1,3) else 3;switch=3 if host==2 else 2;pill(d,[154,360,566][host-1],756,'HOST OPENS',GOLD,170);pill(d,[154,360,566][switch-1],814,'SWITCH LOSES' if a==1 else 'SWITCH WINS',PINK if a==1 else MINT,180)
 elif k=='table':
  for j in range(3):
   y=388+j*128;rr(d,(55,y,665,y+102),NAVY,LINE,2,14);txt(d,84,y+50,'CAR: '+str(j+1),25,WHITE,'lm');txt(d,325,y+50,'STAY WINS' if j==0 else 'STAY LOSES',22,MINT if j==0 else MUTED);txt(d,530,y+50,'SWITCH',18,MUTED);txt(d,630,y+50,'−' if j==0 else '+',38,PINK if j==0 else MINT)
  txt(d,360,820,'1 win  vs.  2 wins',39,MINT,weight='ExtraBold')
 elif k=='hundred':hundred(d,t)
 elif k=='collapse':hundred(d,t,True)
 elif k=='ninety':odds(d,t,1,99)
 elif k=='end':d.ellipse((210,355,510,655),fill=NAVY,outline=MINT,width=3);robot(d,360,500,t,True,2.2);txt(d,360,720,'RETHINK THE FIRST CHOICE.',29,MINT,weight='ExtraBold');txt(d,360,788,'Curiosity is a superpower.',29,WHITE)
 robot(d,103,937,t,k in ('hook','odds','ninety'),.68);txt(d,160,923,'NOVA',19,MINT,'lm','ExtraBold');txt(d,160,950,'PROBABILITY LAB / 001',14,MUTED,'lm','Medium')
 rr(d,(44,988,676,1162),'#0b1427','#344562',2,20)
 line=next(text for start,text in reversed(captions) if start<=t);lines=wrap(line,558,39)
 for j,l in enumerate(lines):txt(d,360,1072+(j-(len(lines)-1)/2)*48,l,39,WHITE)
 txt(d,360,1204,'ORIGINAL AI-ASSISTED EXPLAINER',16,MUTED,weight='Medium');return im


def render(episode, *, cached_only=False):
    scenes = episode.spec['scenes']
    segment = episode.spec['sceneSeconds']
    fps = episode.spec['format']['fps']
    captions = audio(episode, cached_only=cached_only)
    previews = episode.work / 'review'
    previews.mkdir(parents=True, exist_ok=True)
    for index in [0, 3, 6, 10, 12, 14]:
        frame(scenes[index], index, 3.2, captions[index], segment).save(previews / f'preview_{index:02}.png')

    partial = episode.work / 'renders' / 'candidate.mp4'
    partial.parent.mkdir(parents=True, exist_ok=True)
    command = [
        'ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', f'{W}x{H}', '-r', str(fps), '-i', 'pipe:0', '-i', str(episode.work / 'speech' / 'soundtrack.wav'),
        '-vf', 'scale=1080:1920:flags=bicubic', '-c:v', 'libx264', '-preset', 'ultrafast',
        '-crf', '20', '-threads', '4', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a',
        '128k', '-movflags', '+faststart', str(partial),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index, scene_captions in enumerate(captions):
            for number in range(segment * fps):
                encoder.stdin.write(frame(scenes[index], index, number / fps, scene_captions, segment).tobytes())
            print(f'Rendered scene {index + 1:02}', flush=True)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('FFmpeg could not finish encoding the pilot.')
    return partial


def test_narration(episode, *, cached_only=False):
    speech = episode.work / 'speech'
    mp3, captions, _ = scene_narration(
        episode.spec['scenes'], 0, episode.voice, speech / 'cache', cached_only=cached_only,
    )
    samples = decode_voice(episode, mp3)
    if not samples.size or np.max(np.abs(samples)) < 0.001:
        raise NarrationError('The opening clip does not contain audible narration.')
    path = speech / 'narration-test.mp3'
    path.write_bytes(mp3)
    print(f'Checked {len(samples) / SAMPLE_RATE:.2f}s of audio and {len(captions)} caption cues in {path}')
