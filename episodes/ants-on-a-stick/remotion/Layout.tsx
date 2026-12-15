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
    {start: 0, value: <span className="ants-hook">
      100 ants on a<br/><em>1-meter stick</em>
    </span>},
    {start: cues.predict, value: <>How long until<br/><em>all fall off?</em></>},
    {start: cues.reveal, value: <>At most <em>100 seconds!</em></>},
    {start: cues['two-ants'], value: <>Watch just <em>two ants</em></>},
    {start: cues.replay, value: <>Give each ant<br/><em>a badge</em></>},
    {start: cues['bring-back'], value: <>Back to all <em>100 ants</em></>},
    {start: cues.longest, value: <>Longest path: <em>100 cm</em></>},
  ];
  const index = titles.findLastIndex(({start}) => frame >= start);
  const active = titles[index];
  const previous = titles[index - 1];
  const amount = previous ? reveal(frame, active.start) : 1;

  return <>
    {previous && amount < 1 && <div className="ants-title" style={{
      opacity: 1 - amount, translate: `0 ${-10 * amount}px`,
    }}><span>{previous.value}</span></div>}
    <div className="ants-title" style={{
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
    {start: cues.collide, value: {x: 480, y: 920}},
    {start: cues.predict, value: null},
    {start: cues.reveal, value: {x: 540, y: 760}},
    {start: cues['two-ants'], value: {x: 540, y: 900}},
    {start: cues['two-collide'], value: {x: 540, y: 900}},
    {start: cues.replay, value: {x: 540, y: 900}},
    {start: cues.badges, value: {x: 340, y: 860}},
    {start: cues.swap, value: {x: 540, y: 880}},
    {start: cues['gold-straight'], value: {x: 780, y: 900}},
    {start: cues['mint-straight'], value: {x: 300, y: 900}},
    {start: cues['bring-back'], value: {x: 540, y: 900}},
    {start: cues['swap-all'], value: {x: 540, y: 880}},
    {start: cues.longest, value: {x: 540, y: 1080}},
    {start: cues['all-gone'], value: {x: 540, y: 780}},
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
  const emphasis = Math.max(...[cues.reveal, cues.swap, cues['all-gone'], cues['follow-outro']]
    .map((cue) => Math.sin(Math.PI * reveal(frame, cue, 23))));
  const mood = frame < cues.reveal ? 'curious'
    : frame < cues['two-ants'] || frame >= cues.longest ? 'happy' : 'idle';
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - cues['follow-pause'] + 8) / 4);

  return <AbsoluteFill className="ants">
    <div className="ants-brand">ScienceVisualized</div>
    {closing < 1 && <>
      <Diagram/>
      <AbsoluteFill style={{opacity: 1 - closing}}>
        <Title frame={frame} cues={cues}/>
      </AbsoluteFill>
    </>}
    <div className="ants-outro-glow" style={{opacity: closing}}/>
    <div className="ants-sigma" style={{top: actor.y, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={gazeAt(frame, cues, eye)}
        mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-pause']} left={622} centerY={actor.y}/>
    <SigmaFollow variant="pop" cueFrame={cues['follow-outro']} left={710} centerY={actor.y}/>
    <Captions timeline={timeline} className="ants-captions"/>
  </AbsoluteFill>;
}
