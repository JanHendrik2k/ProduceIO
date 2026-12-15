import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const tween = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

type Target = {x: number; y: number};
type GazeBeat = {start: number; target: Target | null};

function direction(target: Target | null, eye: Target) {
  if (!target) return {x: 0, y: 0};
  const dx = (target.x - eye.x) * 1.9;
  const dy = target.y - eye.y;
  const length = Math.max(1, Math.hypot(dx, dy));
  return {x: dx / length, y: dy / length};
}

function gazeAt(frame: number, eye: Target, beats: GazeBeat[]) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const back = direction(beats[index - 1]?.target ?? null, eye);
  const next = direction(beat?.target ?? null, eye);
  const progress = beat ? interpolate(frame, [beat.start, beat.start + 8], [0, 1], tween) : 0;
  return {x: back.x + (next.x - back.x) * progress, y: back.y + (next.y - back.y) * progress};
}

function accent(frame: number, onset: number, duration = 16) {
  const phase = Math.max(0, Math.min(1, (frame - onset) / duration));
  return Math.sin(phase * Math.PI);
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shift = interpolate(frame, [c.intro, c.intro + 21], [0, 1], tween);
  const actorX = 540 - shift * 218;
  const actorTop = 277 + shift * 29;
  const actorWidth = 302 - shift * 47;
  const eye = {x: actorX - actorWidth / 25, y: actorTop + actorWidth * 45 / 160};

  const beats = [
    {start: 0, target: null},
    {start: c.one, target: {x: 258, y: 926}},
    {start: c.two, target: {x: 446, y: 926}},
    {start: c.three, target: {x: 634, y: 926}},
    {start: c.four, target: {x: 822, y: 926}},
    {start: c.question, target: null},
    {start: c.answer, target: {x: 588, y: 1056}},
    {start: c.intro, target: null},
    {start: c.notation, target: {x: 198, y: 985}},
    {start: c.lower, target: {x: 198, y: 1095}},
    {start: c.upper, target: {x: 198, y: 867}},
    {start: c.term, target: {x: 624, y: 985}},
  ];
  const gaze = gazeAt(frame, eye, beats);
  const blinkCenters = [c.guess + 10, c.intro + 24, c.term + 27];
  const blink = Math.max(0, ...blinkCenters.map((center) => 1 - Math.abs(frame - center) / 4));
  const emphasis = Math.max(accent(frame, c.answer), .55 * accent(frame, c.intro, 22),
    .6 * accent(frame, c.term, 20));
  const mood = frame >= c.answer && frame < c.notation ? 'happy'
    : frame >= c.question && frame < c.answer ? 'curious' : 'idle';
  const showName = interpolate(frame, [c.intro + 7, c.intro + 23], [0, 1], tween);
  return <AbsoluteFill className="sigma-demo">
    <div className="sigma-brand">NOVA</div>
    <Diagram/>
    <div className="sigma-actor" style={{top: actorTop, left: actorX, width: actorWidth}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <div className="sigma-name" style={{opacity: showName, transform: 'translateX(' + (14 * (1 - showName)) + 'px)'}}>Sigma</div>
    <Captions timeline={timeline} className="sigma-captions"/>
  </AbsoluteFill>;
}
