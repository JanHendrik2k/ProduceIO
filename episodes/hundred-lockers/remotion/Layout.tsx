import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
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
type Beat<T> = {start: number; value: T};

function reveal(frame: number, start: number, length = 14) {
  return interpolate(frame, [start, start + length], [0, 1], ease);
}

function Title({frame, cues}: {frame: number; cues: Cues}) {
  const titles: Beat<ReactNode>[] = [
    {start: 0, value: <span className="lockers-hook">
      100 closed<br/><em>lockers</em>
    </span>},
    {start: cues.predict, value: <>How many<br/><em>stay open?</em></>},
    {start: cues.reveal, value: <>Just <em>10 squares</em><br/>stay open!</>},
    {start: cues['one-locker'], value: <>Watch just<br/><em>one locker</em></>},
    {start: cues.twelve, value: <>Locker 12:<br/><em>6 factors</em></>},
    {start: cues.sixteen, value: <>Locker 16:<br/><em>a 4 × 4 square</em></>},
    {start: cues.generalize, value: <>Only <em>squares</em><br/>stay open</>},
  ];
  const index = titles.findLastIndex(({start}) => frame >= start);
  const active = titles[index];
  const previous = titles[index - 1];
  const amount = previous ? reveal(frame, active.start) : 1;

  return <>
    {previous && amount < 1 && <div className="lockers-title" style={{
      opacity: 1 - amount, translate: `0 ${-10 * amount}px`,
    }}><span>{previous.value}</span></div>}
    <div className="lockers-title" style={{
      opacity: amount, translate: `0 ${10 * (1 - amount)}px`,
    }}><span>{active.value}</span></div>
  </>;
}

function direction(point: Point | null, eye: Point): Point {
  if (!point) return {x: 0, y: 0};
  const dx = (point.x - eye.x) * 2.1;
  const dy = point.y - eye.y;
  const length = Math.max(1, Math.hypot(dx, dy));
  return {x: dx / length, y: dy / length};
}

function gazeAt(frame: number, cues: Cues, eye: Point) {
  const beats: Beat<Point | null>[] = [
    {start: 0, value: null},
    {start: 10, value: {x: 540, y: 920}},
    {start: cues.s1, value: {x: 340, y: 880}},
    {start: cues.s2, value: {x: 740, y: 880}},
    {start: cues.s3, value: {x: 540, y: 940}},
    {start: cues.predict, value: null},
    {start: cues.reveal, value: {x: 540, y: 880}},
    {start: cues['one-locker'], value: {x: 540, y: 900}},
    {start: cues.twelve, value: {x: 540, y: 920}},
    {start: cues['rect-1'], value: {x: 540, y: 840}},
    {start: cues['rect-2'], value: {x: 540, y: 860}},
    {start: cues['rect-3'], value: {x: 540, y: 880}},
    {start: cues['twelve-closed'], value: {x: 540, y: 1120}},
    {start: cues.sixteen, value: {x: 540, y: 920}},
    {start: cues['sq-4'], value: {x: 540, y: 880}},
    {start: cues['self-pair'], value: {x: 540, y: 1080}},
    {start: cues['sixteen-open'], value: {x: 540, y: 780}},
    {start: cues.generalize, value: {x: 540, y: 900}},
    {start: cues['outro-move'], value: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const active = beats[index];
  const from = direction(beats[index - 1]?.value ?? null, eye);
  const to = direction(active.value, eye);
  const mix = reveal(frame, active.start, 10);
  return {x: from.x + (to.x - from.x) * mix, y: from.y + (to.y - from.y) * mix};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const cues = timeline.cues;
  const closing = reveal(frame, cues['outro-move'], 20);
  const actor = {y: 421 + 539 * closing, width: 226 + 267 * closing};
  const eye = {x: 540 - .04 * actor.width, y: actor.y - .28125 * actor.width};
  const emphasis = Math.max(...[cues.reveal, cues['sq-4'], cues['sixteen-open'], cues['follow-outro']]
    .map((cue) => Math.sin(Math.PI * reveal(frame, cue, 23))));
  const mood = frame < cues.reveal ? 'curious'
    : frame < cues['one-locker'] || frame >= cues['sixteen-open'] ? 'happy' : 'idle';
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - cues['follow-pause'] + 8) / 4);

  return <AbsoluteFill className="lockers">
    <div className="lockers-brand">ScienceVisualized</div>
    {closing < 1 && <>
      <Diagram/>
      <AbsoluteFill style={{opacity: 1 - closing}}>
        <Title frame={frame} cues={cues}/>
      </AbsoluteFill>
    </>}
    <div className="lockers-outro-glow" style={{opacity: closing}}/>
    <div className="lockers-sigma" style={{top: actor.y, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={gazeAt(frame, cues, eye)}
        mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-pause']} left={622} centerY={actor.y}/>
    <SigmaFollow variant="pop" cueFrame={cues['follow-outro']} left={710} centerY={actor.y}/>
    <Captions timeline={timeline} className="lockers-captions"/>
  </AbsoluteFill>;
}
