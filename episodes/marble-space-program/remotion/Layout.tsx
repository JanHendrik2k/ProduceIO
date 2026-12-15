import {AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps} from '../../../remotion/src/types';
import Chamber from './Chamber';
import './style.css';

const tween = {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
  easing: Easing.inOut(Easing.cubic),
} as const;

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue]) ?? timeline.shots[0];
  const stack = frame >= c.stack;
  const guessing = frame >= c.guess && frame < c.replay;
  const replay = frame >= c.replay && frame < c.launch;
  const launch = frame >= c.launch;
  const space = frame >= c.space;
  const close = interpolate(frame, [c['follow-outro'] - 9, c['follow-outro'] + 9], [0, 1], tween);
  const reveal = interpolate(frame, [c.space, c.space + 7], [.78, 1], tween);
  const centerX = 774 - 234 * close;
  const centerY = 1276 - 361 * close;
  const sigmaWidth = 171 + 213 * close;
  const rise = interpolate(frame, [c.launch, c.height], [0, 1], tween);
  const impact = Math.max(0, 1 - Math.abs(frame - c.stack - 47) / 11);
  const astonished = frame >= c.stack + 40 && !replay && !launch;
  const face = {
    x: -.74 * (1 - close) + .12 * close,
    y: (launch ? -.58 - .34 * rise : replay ? -.87 : -.68) * (1 - close),
  };
  const blink = Math.max(0, ...[c.solo + 64, c.guess + 22, c.return + 21, c['follow-outro'] + 46]
    .map((point) => 1 - Math.abs(frame - point) / 4));
  const title = space ? <>BRO IS<br/>GONE</>
    : launch ? <>LIFTOFF</>
      : replay ? <>THE IMPACT</>
        : guessing ? <>HOW HIGH?</>
          : <>CAN A MARBLE<br/>GO TO SPACE?</>;
  const status = space ? 'MISSION COMPLETE'
    : launch ? 'STACKED BOUNCE'
      : replay ? 'COLLISION REPLAY'
        : stack ? 'MARBLE + HEAVY BALL'
          : frame >= c.solo ? 'MARBLE ONLY'
            : 'STARTING DROP TEST';

  return <AbsoluteFill className="marble-space">
    <div className="marble-wash" style={{opacity: space ? 1 : .45}}/>
    <div className="marble-brand"><span/>ScienceVisualized</div>
    <div className="marble-title" style={{opacity: (space ? reveal : 1) * (1 - close),
      transform: `translateY(${close * -38}px)`}}><span>{title}</span></div>
    <div className="marble-window" style={{opacity: 1 - close, transform: `scale(${1 - .06 * close})`}}>
      {!replay && <Chamber timeline={timeline} shot={shot}/>}
      {replay && <OffthreadVideo src={staticFile('math/proof.mp4')} className="marble-replay" muted/>}
      <div className="marble-status" style={{color: space ? '#c4caff' : launch ? '#ffcd86' : '#d2e3f7'}}>
        <div className="marble-status-light" style={{background: space ? '#ad9afa' : replay || stack && !launch ? '#64c8ff' : '#ffb84a'}}/>
        {status}
      </div>
      {(replay || launch && !space) &&
        <div className="marble-condition">IDEAL ELASTIC BOUNCE · M ≫ m</div>}
    </div>
    <div className="marble-sigma" style={{left: centerX, top: centerY, width: sigmaWidth}}>
      <SigmaNarrator timeline={timeline} gaze={face} emphasis={Math.max(impact, .6 * rise * (1 - close))}
        mood={space || close > .4 ? 'happy' : astonished || replay ? 'curious' : 'idle'} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={c['follow-mid']} left={473} centerY={centerY}/>
    <SigmaFollow variant="pop" cueFrame={c['follow-outro']} left={716} centerY={centerY + 11}/>
    <div className="marble-caption-glow"/>
    <Captions timeline={timeline} className="marble-captions"/>
  </AbsoluteFill>;
}
