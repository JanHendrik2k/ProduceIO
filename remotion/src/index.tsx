import {useEffect} from 'react';
import type {ComponentType} from 'react';
import {AbsoluteFill, Audio, Composition, Img, Sequence, interpolate,
  staticFile, useCurrentFrame, useDelayRender} from 'remotion';
import type {BoardProps, LayoutProps, Shot, Timeline} from './types';
import './style.css';

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
type Props = {timeline: Timeline | null};

function useInterDisplay() {
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  useEffect(() => {
    const handle = delayRender('Loading the Inter Display typeface');
    const fonts = [
      new FontFace('Inter Display', `url(${staticFile('fonts/InterDisplay-Bold.otf')})`, {weight: '700'}),
      new FontFace('Inter Display', `url(${staticFile('fonts/InterDisplay-ExtraBold.otf')})`, {weight: '800'}),
      new FontFace('Inter Display', `url(${staticFile('fonts/InterDisplay-Medium.otf')})`, {weight: '500'}),
    ];
    Promise.all(fonts.map((font) => font.load())).then((loaded) => {
      loaded.forEach((font) => document.fonts.add(font));
      continueRender(handle);
    }).catch(cancelRender);
    return () => continueRender(handle);
  }, [delayRender, continueRender, cancelRender]);
}

const Presenter = ({shot, previous, sinceCut, poses}: {
  shot: Shot; previous: Shot | undefined; sinceCut: number; poses: string[];
}) => {
  const frame = useCurrentFrame();
  const change = shot.pose === previous?.pose ? 1 : interpolate(sinceCut, [0, 9], [0, 1], clamp);
  return <div className="presenter" style={{transform: `translateY(${Math.sin(frame / 23) * 3}px)`}}>
    <div className="halo" />
    <div className="portrait-window">
      {poses.map((pose) => {
        const faceIn = shot.pose === pose ? change : previous?.pose === pose ? 1 - change : 0;
        return <Img key={pose} src={staticFile(`character/${pose}.png`)}
          style={{opacity: faceIn, transform: `translateX(${(1 - faceIn) * 12}px)`}} />;
      })}
    </div>
  </div>;
};

export const Captions = ({timeline, className = 'caption'}: LayoutProps & {className?: string}) => {
  const frame = useCurrentFrame();
  const caption = timeline.captions.find(({from, to}) => frame >= from && frame < to);
  if (!caption) return null;
  return <div className={className} style={{fontSize: timeline.captionFontSize, width: timeline.captionWidth}}>
    {caption.lines.map((line, index) => <div key={index}>
      {line.map((word, wordIndex) => <span key={wordIndex}
        className={frame >= word.from && frame < word.to ? 'active-word' : undefined}>
        {wordIndex === 0 ? word.text : ` ${word.text}`}
      </span>)}
    </div>)}
  </div>;
};

const Episode = ({timeline, Board}: {timeline: Timeline; Board: ComponentType<BoardProps>}) => {
  const frame = useCurrentFrame();
  const shotIndex = timeline.shots.findLastIndex((shot) => frame >= timeline.cues[shot.cue]);
  const shot = timeline.shots[shotIndex];
  const sinceCut = frame - timeline.cues[shot.cue];
  const entering = shotIndex === 0 ? 1 : interpolate(sinceCut, [0, 10], [.54, 1], clamp);
  return <AbsoluteFill className="episode">
    <div className="brand"><span className="brand-mark" />NOVA<span className="brand-bar" />THE CURIOSITY LAB</div>
    <div className="heading" style={{opacity: entering, transform: `translateY(${(1 - entering) * 22}px)`}}>
      {shot.title}
    </div>
    <div className="board">
      <Board timeline={timeline} shot={shot} />
    </div>
    <Presenter poses={timeline.poses} shot={shot} previous={timeline.shots[shotIndex - 1]} sinceCut={sinceCut} />
    <Captions timeline={timeline} />
    <div className="progress"><span style={{width: `${100 * (frame + 1) / timeline.duration}%`}} /></div>
  </AbsoluteFill>;
};

export function createEpisodeRoot(Board: ComponentType<BoardProps>, Layout?: ComponentType<LayoutProps>) {
  const Content = ({timeline}: LayoutProps) => {
    useInterDisplay();
    return <>
      {Layout ? <Layout timeline={timeline} /> : <Episode timeline={timeline} Board={Board} />}
      <Sequence from={timeline.voiceFrom} layout="none">
        <Audio src={staticFile('speech/narration.wav')} />
      </Sequence>
      <Audio src={staticFile('audio/chimes.wav')} />
    </>;
  };
  const Short = ({timeline}: Props) => timeline ? <Content timeline={timeline} /> : null;
  const Root = () => <Composition id="MathEpisode" component={Short} width={1080} height={1920}
    fps={30} durationInFrames={1} defaultProps={{timeline: null} as Props}
    calculateMetadata={({props}: {props: Props}) => props.timeline ? {
      durationInFrames: props.timeline.duration,
      fps: props.timeline.fps,
      width: props.timeline.width,
      height: props.timeline.height,
    } : {}} />;
  return Root;
}
