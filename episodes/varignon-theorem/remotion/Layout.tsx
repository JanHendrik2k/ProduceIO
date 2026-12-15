import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {ReactNode} from 'react';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const smooth = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const fade = (frame: number, cue: number, frames = 16) =>
  interpolate(frame, [cue, cue + frames], [0, 1], smooth);

type Cues = Timeline['cues'];
type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};

function Transition({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  if (index < 0) return null;

  const active = beats[index];
  const previous = beats[index - 1];
  const amount = !previous && active.start === 0 ? 1 : fade(frame, active.start);
  return <>
    {previous && amount < 1 && <div key={previous.start} className={className} style={{
      opacity: 1 - amount, transform: `translateY(${-12 * amount}px)`,
    }}>{previous.content}</div>}
    <div key={active.start} className={className} style={{
      opacity: amount, transform: `translateY(${12 * (1 - amount)}px)`,
    }}>{active.content}</div>
  </>;
}

function Heading({frame, cues: c}: {frame: number; cues: Cues}) {
  const beats = [
    {start: 0, content: <>Can you make<br/>exactly half?</>},
    {start: c.half, content: <>Exactly <span className="varignon-mint">half.</span></>},
    {start: c['first-diagonal'], content: <>Draw a diagonal</>},
    {start: c['parallel-pairs'], content: <>A parallelogram</>},
    {start: c['first-quarter'], content: <>Count the corners</>},
    {start: c.drag, content: <>Half, every time</>},
    {start: c.theorem, content: <>Varignon’s theorem</>},
  ];
  return <Transition frame={frame} beats={beats} className="varignon-heading"/>;
}

function Quarter({color, label, x, opacity}: {
  color: 'gold' | 'sky';
  label: string;
  x: number;
  opacity: number;
}) {
  return <span className={`varignon-quarter varignon-${color}`} style={{
    left: `calc(50% + ${x}px)`, opacity,
  }}>
    <span className="varignon-quarter-value">¼</span>
    <span className="varignon-quarter-label">{label} corners</span>
  </span>;
}

function Readout({frame, cues: c}: {frame: number; cues: Cues}) {
  const blue = fade(frame, c['blue-total'], 20);
  const half = fade(frame, c['middle-left'], 16);
  const beats = [
    {start: c.half, content: <span className="varignon-mint">½ of the original area</span>},
    {start: c['first-diagonal'], content: null},
    {start: c['scale-triangle'] + 35, content: <span className="varignon-gold">½ width · ½ height</span>},
    {start: c['short-edge'], content: <span className="varignon-gold">Parallel to the diagonal</span>},
    {start: c['second-diagonal'], content: <span className="varignon-sky">Parallel to the other diagonal</span>},
    {start: c['parallel-pairs'], content: <>Opposite sides are parallel</>},
    {start: c['first-quarter'], content: null},
    {start: c['yellow-total'], content: <div className="varignon-quarter-pair">
      <Quarter color="gold" label="Yellow" x={-135 * blue} opacity={1}/>
      <span className="varignon-quarter-join" style={{opacity: blue}}>+</span>
      <Quarter color="sky" label="Blue" x={135} opacity={blue}/>
    </div>},
    {start: c.subtract, content: <div className="varignon-area">
      <span>1 − </span><span className="varignon-gold">¼</span><span> − </span>
      <span className="varignon-sky">¼</span>
      <span style={{
        display: 'inline-block', opacity: half, width: 133 * half, whiteSpace: 'pre',
      }}> = <span className="varignon-mint">½</span></span>
      <div className="varignon-area-label" style={{opacity: half}}>Area left inside</div>
    </div>},
    {start: c.theorem, content: <span className="varignon-mint">½ of the original area</span>},
  ];
  return <Transition frame={frame} beats={beats} className="varignon-readout"/>;
}

function gazeDirection(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - eye.x) * 1.8;
  const y = target.y - eye.y;
  const norm = Math.max(1, Math.hypot(x, y));
  return {x: x / norm, y: y / norm};
}

function narratorGaze(frame: number, c: Cues, actor: Point) {
  const beats = [
    {start: 0, content: null},
    {start: 13, content: {x: 540, y: 880}},
    {start: c.midpoints, content: {x: 800, y: 840}},
    {start: c.connect, content: {x: 540, y: 880}},
    {start: c.predict, content: null},
    {start: c.half, content: {x: 560, y: 906}},
    {start: c['first-diagonal'], content: {x: 432, y: 770}},
    {start: c['top-triangle'], content: {x: 700, y: 745}},
    {start: c.shrink, content: {x: 790, y: 719}},
    {start: c['matching-edge'], content: {x: 370, y: 1020}},
    {start: c['second-diagonal'], content: {x: 432, y: 930}},
    {start: c['first-quarter'], content: {x: 753, y: 745}},
    {start: c['yellow-total'], content: {x: 560, y: 1240}},
    {start: c['second-quarter'], content: {x: 475, y: 935}},
    {start: c['blue-corners'], content: {x: 335, y: 700}},
    {start: c['blue-total'], content: {x: 660, y: 1240}},
    {start: c.subtract, content: {x: 540, y: 910}},
    {start: c.drag, content: {x: 415, y: 650}},
    {start: c.theorem, content: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const eye = {x: actor.x - 8, y: actor.y + 50};
  const origin = gazeDirection(beats[index - 1]?.content ?? null, eye);
  const target = gazeDirection(beat.content, eye);
  const mix = index === 0 ? 1 : fade(frame, beat.start, 13);
  return {x: origin.x + (target.x - origin.x) * mix, y: origin.y + (target.y - origin.y) * mix};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const focus = fade(frame, c['first-diagonal'], 24) * (1 - fade(frame, c.theorem, 24));
  const actor = {x: 540 - 108 * focus, y: 399 + 4 * focus};
  const gaze = narratorGaze(frame, c, actor);
  const mood = frame >= c.theorem || (frame >= c.half && frame < c['first-diagonal']) ? 'happy'
    : frame < c.half ? 'curious' : 'idle';
  const emphasis = Math.max(...[c.half, c['middle-left'], c.theorem].map((cue) =>
    Math.sin(Math.PI * fade(frame, cue, 22)),
  ));
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (c.half - 11)) / 4);

  return <AbsoluteFill className="varignon">
    <div className="varignon-brand">ScienceVisualized</div>
    <Diagram/>
    <Heading frame={frame} cues={c}/>
    <div className="varignon-sigma" style={{left: actor.x, top: actor.y}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <Readout frame={frame} cues={c}/>
    <Captions timeline={timeline} className="varignon-captions"/>
  </AbsoluteFill>;
}
