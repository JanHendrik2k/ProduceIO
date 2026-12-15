import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const smooth = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const progress = (frame: number, start: number, duration = 16) =>
  interpolate(frame, [start, start + duration], [0, 1], smooth);

type Cues = Timeline['cues'];
type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};

function Transition({frame, className, beats}: {
  frame: number;
  className: string;
  beats: Beat<ReactNode>[];
}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  if (index < 0) return null;

  const current = beats[index];
  const previous = beats[index - 1];
  const amount = current.start === 0 ? 1 : progress(frame, current.start);
  return <>
    {previous?.content && amount < 1 && <div className={className} style={{
      opacity: 1 - amount, transform: `translateY(${-12 * amount}px)`,
    }}>{previous.content}</div>}
    {current.content && <div className={className} style={{
      opacity: amount, transform: `translateY(${12 * (1 - amount)}px)`,
    }}>{current.content}</div>}
  </>;
}

function Readout({frame, cues: c}: {frame: number; cues: Cues}) {
  const sample = progress(frame, c.final, 20);
  const beats = [
    {start: c.question, content: <>What counts as a hit? <span className="buffon-gold">Crossing a line.</span></>},
    {start: c.angle, content: null},
    {start: c.band, content: <span className="buffon-mint">Landing zone for a hit</span>},
    {start: c['half-chance'], content: <>Half the reach <span className="buffon-mint">→</span> half the chance</>},
    {start: c.scale, content: <>2× the length <span className="buffon-mint">→</span> 2× the average hits</>},
    {start: c.loop, content: null},
    {start: c.add, content: <>Add the sides’ average hits</>},
    {start: c.total, content: <><span className="buffon-lavender">Total length</span> sets the average</>},
    {start: c.circle, content: null},
    {start: c.two, content: <><span className="buffon-coral">2 crossing points</span></>},
    {start: c.rim, content: <>Circumference <span className="buffon-lavender">= π toothpicks</span></>},
    {start: c.average, content: <><span className="buffon-lavender">π toothpicks</span> → <span className="buffon-coral">2 crossings</span></>},
    {start: c.divide, content: <><span className="buffon-gold">1 toothpick</span> → <span className="buffon-mint">2/π crossings on average</span></>},
    {start: c.chance, content: <div className="buffon-result"><span className="buffon-mint">2/π</span>
      <span className="buffon-result-label">chance of a hit</span></div>},
    {start: c.percent, content: <div className="buffon-result"><span className="buffon-mint">2/π ≈ 64%</span>
      <span className="buffon-result-label">chance of a hit</span></div>},
    {start: c.try, content: null},
    {start: c.estimate, content: <div className="buffon-estimator">
      <div><span className="buffon-mint">π ≈</span> <span className="buffon-fraction">
        <span>2 × throws</span><span>hits</span>
      </span></div>
      <div className="buffon-sample" style={{opacity: sample}}>100,000 simulated throws · 63,752 hits · <span className="buffon-mint">3.137</span></div>
    </div>},
  ];
  return <Transition frame={frame} className="buffon-readout" beats={beats}/>;
}

function direction(target: Point | null, eye: Point) {
  if (!target) return {x: 0, y: 0};
  const x = 2 * (target.x - eye.x);
  const y = target.y - eye.y;
  const norm = Math.max(1, Math.hypot(x, y));
  return {x: x / norm, y: y / norm};
}

function gazeAt(frame: number, eye: Point, beats: Beat<Point | null>[]) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const target = direction(beats[index].content, eye);
  const previous = direction(beats[index - 1]?.content ?? null, eye);
  const amount = progress(frame, beats[index].start, 12);
  return {x: previous.x + (target.x - previous.x) * amount, y: previous.y + (target.y - previous.y) * amount};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue]) ?? timeline.shots[0];
  const headings = [
    {start: 0, content: <>Can a toothpick<br/>measure <span className="buffon-mint">π?</span></>},
    {start: c.angle, content: <>Which landings cross?</>},
    {start: c.loop, content: <>Join the pieces</>},
    {start: c.slide, content: <>Slide the <span className="buffon-lavender">circle</span></>},
    {start: c.divide, content: <>What are the odds?</>},
    {start: c.try, content: <>Try Buffon’s needle</>},
  ];
  const focus = progress(frame, c.angle, 22) * (1 - progress(frame, c.try, 22));
  const actor = {x: 540 - 95 * focus, y: 351 + 5 * focus};
  const eye = {x: actor.x - 8, y: actor.y + 46};
  const gaze = gazeAt(frame, eye, [
    {start: 0, content: null},
    {start: c.spacing, content: {x: 770, y: 910}},
    {start: c.drop, content: {x: 500, y: 890}},
    {start: c.question, content: null},
    {start: c.angle, content: {x: 540, y: 840}},
    {start: c.tip, content: {x: 430, y: 940}},
    {start: c.band, content: {x: 690, y: 883}},
    {start: c.half, content: {x: 565, y: 912}},
    {start: c['any-angle'], content: {x: 540, y: 852}},
    {start: c.loop, content: {x: 540, y: 854}},
    {start: c.add, content: {x: 650, y: 900}},
    {start: c.circle, content: {x: 540, y: 852}},
    {start: c.two, content: {x: 630, y: 850}},
    {start: c.rim, content: {x: 690, y: 830}},
    {start: c.divide, content: {x: 540, y: 1300}},
    {start: c.percent, content: null},
    {start: c.try, content: {x: 540, y: 870}},
    {start: c.estimate, content: {x: 540, y: 1300}},
    {start: c.final, content: null},
  ]);
  const mood = frame >= c.two && frame < c.rim || frame >= c.percent && frame < c.try || frame >= c.final
    ? 'happy' : shot.pose === 'curious' ? 'curious' : 'idle';
  const emphasis = Math.max(...[c.drop, c.two, c.percent, c.final].map((cue) =>
    Math.sin(Math.PI * progress(frame, cue, 22)),
  ));
  const blinkPhase = (frame / timeline.fps + .4) % 3.8;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.65) / .1,
    1 - Math.abs(frame - (c.angle - 12)) / 4);

  return <AbsoluteFill className="buffon">
    <div className="buffon-brand">ScienceVisualized</div>
    <Transition frame={frame} className="buffon-heading" beats={headings}/>
    <Diagram/>
    <div className="buffon-sigma" style={{left: actor.x, top: actor.y}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <Readout frame={frame} cues={c}/>
    <Captions timeline={timeline} className="buffon-captions"/>
  </AbsoluteFill>;
}
