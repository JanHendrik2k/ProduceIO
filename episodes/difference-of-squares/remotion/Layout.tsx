import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {ReactNode} from 'react';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const ease = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

type Cues = Timeline['cues'];
type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};

const progress = (frame: number, start: number, duration = 15) =>
  interpolate(frame, [start, start + duration], [0, 1], ease);

function Stage({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  if (index < 0) return null;

  const active = beats[index];
  const previous = beats[index - 1];
  const amount = active.start === 0 ? 1 : progress(frame, active.start);
  return <>
    {previous?.content && amount < 1 && <div key={previous.start} className={className} style={{
      opacity: 1 - amount, transform: `translateY(${-10 * amount}px)`,
    }}>{previous.content}</div>}
    {active.content && <div key={active.start} className={className} style={{
      opacity: amount, transform: `translateY(${10 * (1 - amount)}px)`,
    }}>{active.content}</div>}
  </>;
}

function Product({factors, answer, width, reveal}: {
  factors: string;
  answer: string;
  width: number;
  reveal: number;
}) {
  return <div className="difference-product">
    <span>{factors}</span>
    <span className="difference-operator">=</span>
    <span className="difference-result" style={{width: 54 + (width - 54) * reveal}}>
      <span className="difference-unknown" style={{opacity: 1 - reveal}}>?</span>
      <span className="difference-value" style={{opacity: reveal}}>{answer}</span>
    </span>
  </div>;
}

function Heading({frame, cues, challengeReveal}: {frame: number; cues: Cues; challengeReveal: number}) {
  const beats = [
    {start: 0, content: <Product factors="47 × 53" answer="2,491" width={252}
      reveal={progress(frame, cues.answer, 19)}/>},
    {start: cues.general, content: <span className="difference-title">Difference of squares</span>},
    {start: cues.challenge, content: <Product factors="98 × 102" answer="9,996" width={278}
      reveal={progress(frame, challengeReveal, 19)}/>},
  ];
  return <Stage frame={frame} beats={beats} className="difference-heading"/>;
}

function Readout({frame, cues, fps}: {frame: number; cues: Cues; fps: number}) {
  const remove = progress(frame, cues.subtract, 20);
  const removeNumeric = progress(frame, cues['area-removed'], 16);
  const four = progress(frame, cues['challenge-answer'], 14);
  const beats = [
    {start: cues.area, content: <div className="difference-identity">
      <span>50²</span>
      <span style={{maxWidth: 140 * removeNumeric, overflow: 'hidden', opacity: removeNumeric, whiteSpace: 'pre'}}>
        <span className="difference-operator">{' − '}</span><span className="difference-corner">3²</span>
      </span>
    </div>},
    {start: cues['area-removed'] + fps, content: <span>2,500 <span className="difference-operator">−</span>{' '}
      <span className="difference-corner">9</span></span>},
    {start: cues.general, content: null},
    {start: cues.rule, content: <div className="difference-identity">
      <span>(a − b)(a + b) <span className="difference-operator">=</span>{' '}
        <span className="difference-value">a²</span>{' '}<span className="difference-operator">−</span>{' '}
        <span className="difference-exchange" style={{width: 35 + 32 * remove}}>
          <span className="difference-unknown" style={{opacity: 1 - remove}}>?</span>
          <span style={{opacity: remove}}>b²</span>
        </span></span>
    </div>},
    {start: cues.challenge, content: null},
    {start: cues['challenge-distance'] + Math.round(.8 * fps), content: <span>
      100² <span className="difference-operator">−</span>{' '}
      <span className="difference-exchange" style={{width: 60 - 25 * four}}>
        <span style={{opacity: 1 - four}}>2²</span><span style={{opacity: four}}>4</span>
      </span>
    </span>},
  ];
  return <Stage frame={frame} beats={beats} className="difference-readout"/>;
}

function gazeDirection(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - eye.x) * 1.9;
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, cues: Cues, eye: Point, challengeReveal: number) {
  const beats: (Beat<Point | null> & {duration?: number})[] = [
    {start: 0, content: null},
    {start: 18, content: {x: 300, y: 900}},
    {start: 36, content: {x: 780, y: 900}},
    {start: cues.midpoint, content: {x: 540, y: 900}},
    {start: cues['start-square'], content: {x: 520, y: 840}},
    {start: cues['cut-strip'], content: {x: 440, y: 1080}},
    {start: cues['spot-corner'], content: {x: 790, y: 1150}},
    {start: cues['remove-corner'], content: {x: 485, y: 1205}, duration: 22},
    {start: cues['rotate-strip'], content: {x: 585, y: 1030}},
    {start: cues['rotate-strip'] + 22, content: {x: 745, y: 911}},
    {start: cues.dimensions, content: {x: 303, y: 894}},
    {start: cues['side-width'], content: {x: 665, y: 674}},
    {start: cues.area, content: {x: 525, y: 1340}},
    {start: cues.answer, content: {x: 783, y: 283}},
    {start: cues.general, content: null},
    {start: cues['same-cut'], content: {x: 717, y: 980}},
    {start: cues.rule, content: {x: 604, y: 1340}},
    {start: cues.subtract, content: {x: 780, y: 1340}},
    {start: cues.challenge, content: null},
    {start: cues['challenge-distance'], content: {x: 541, y: 888}},
    {start: cues['challenge-answer'] - 32, content: null},
    {start: cues['challenge-answer'], content: {x: 662, y: 1340}},
    {start: challengeReveal, content: {x: 810, y: 283}},
    {start: challengeReveal + 51, content: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const from = gazeDirection(beats[index - 1]?.content ?? null, eye);
  const to = gazeDirection(beat.content, eye);
  const amount = progress(frame, beat.start, beat.duration ?? 11);
  return {x: from.x + (to.x - from.x) * amount, y: from.y + (to.y - from.y) * amount};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const {cues, fps} = timeline;
  const four = cues['challenge-answer'];
  const challengeReveal = four + Math.round(.64 * fps);
  const slideLeft = progress(frame, cues['start-square'], 26) * (1 - progress(frame, cues.answer, 26));
  const actorX = 540 - 69 * slideLeft;
  const eye = {x: actorX - 8, y: 408};
  const gaze = gazeAt(frame, cues, eye, challengeReveal);
  const mood = frame >= challengeReveal || (frame >= cues.answer && frame < cues.general) ? 'happy'
    : frame < cues['start-square'] || frame >= cues.challenge ? 'curious' : 'idle';
  const emphasis = Math.max(...[cues.answer, challengeReveal].map((cue) =>
    Math.sin(Math.PI * progress(frame, cue, 24)),
  ));
  const blinkPhase = (frame / fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (four - 24)) / 4);

  return <AbsoluteFill className="difference">
    <div className="difference-brand">ScienceVisualized</div>
    <Diagram/>
    <Heading frame={frame} cues={cues} challengeReveal={challengeReveal}/>
    <div className="difference-sigma" style={{left: actorX}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <Readout frame={frame} cues={cues} fps={fps}/>
    <Captions timeline={timeline} className="difference-captions"/>
  </AbsoluteFill>;
}
