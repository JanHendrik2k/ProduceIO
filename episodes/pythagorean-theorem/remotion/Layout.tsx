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
    {start: 0, value: <span className="pythagorean-hook">
      One hole<br/><em>into two?</em>
    </span>},
    {start: cues['same-area'], value: <>Same <em>empty area</em></>},
    {start: cues['first-arrangement'], value: <>Why is it a square?</>},
    {start: cues.slide, value: <>Two slides</>},
    {start: cues['two-holes'], value: <>Two square gaps</>},
    {start: cues.equation, value: <>Pythagorean theorem</>},
  ];
  const index = titles.findLastIndex(({start}) => frame >= start);
  const active = titles[index];
  const previous = titles[index - 1];
  const amount = previous ? reveal(frame, active.start) : 1;

  return <>
    {previous && amount < 1 && <div className="pythagorean-title" style={{
      opacity: 1 - amount, translate: `0 ${-10 * amount}px`,
    }}><span>{previous.value}</span></div>}
    <div className="pythagorean-title" style={{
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
    {start: 12, value: {x: 722, y: 697}},
    {start: cues['one-hole'], value: {x: 540, y: 880}},
    {start: cues.preview, value: {x: 760, y: 670}},
    {start: cues.preview + 72, value: {x: 320, y: 670}},
    {start: cues.predict, value: null},
    {start: cues['same-area'], value: {x: 540, y: 880}},
    {start: cues.legs, value: {x: 258, y: 1088}},
    {start: cues['four-sides'], value: {x: 641, y: 734}},
    {start: cues['acute-angles'], value: {x: 497, y: 1209}},
    {start: cues['c-area'], value: {x: 540, y: 880}},
    {start: cues.slide, value: {x: 760, y: 670}},
    {start: cues.slide + 25, value: {x: 402, y: 1030}},
    {start: cues.slide + 49, value: {x: 320, y: 670}},
    {start: cues.slide + 75, value: {x: 627, y: 1090}},
    {start: cues['two-holes'], value: {x: 713, y: 772}},
    {start: cues['same-frame'], value: {x: 312, y: 890}},
    {start: cues['same-triangles'], value: {x: 763, y: 890}},
    {start: cues.compare, value: {x: 540, y: 916}},
    {start: cues.equation, value: null},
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
  const emphasis = Math.max(...[cues['same-area'], cues['right-angle'], cues.equation, cues['follow-outro']]
    .map((cue) => Math.sin(Math.PI * reveal(frame, cue, 23))));
  const mood = frame < cues['same-area'] ? 'curious'
    : frame < cues['first-arrangement'] || frame >= cues.equation ? 'happy' : 'idle';
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - cues['follow-pause'] + 8) / 4);

  return <AbsoluteFill className="pythagorean">
    <div className="pythagorean-brand">ScienceVisualized</div>
    {closing < 1 && <>
      <Diagram/>
      <AbsoluteFill style={{opacity: 1 - closing}}>
        <Title frame={frame} cues={cues}/>
        {frame >= cues.equation && <div className="pythagorean-equation"
          style={{opacity: reveal(frame, cues.equation, 17)}}>
          <span className="pythagorean-a">a²</span>
          <span>+</span>
          <span className="pythagorean-b">b²</span>
          <span>=</span>
          <span className="pythagorean-c">c²</span>
        </div>}
      </AbsoluteFill>
    </>}
    <div className="pythagorean-outro-glow" style={{opacity: closing}}/>
    <div className="pythagorean-sigma" style={{top: actor.y, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={gazeAt(frame, cues, eye)}
        mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-pause']} left={622} centerY={actor.y}/>
    <SigmaFollow variant="pop" cueFrame={cues['follow-outro']} left={710} centerY={actor.y}/>
    <Captions timeline={timeline} className="pythagorean-captions"/>
  </AbsoluteFill>;
}
