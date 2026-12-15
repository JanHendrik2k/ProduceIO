import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

type Point = {x: number; y: number};
type Beat<T> = {start: number; value: T};

const easing = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const progress = (frame: number, start: number, length = 16) =>
  interpolate(frame, [start, start + length], [0, 1], easing);

const mix = (from: number, to: number, amount: number) => from + (to - from) * amount;

function Heading({frame, beats}: {frame: number; beats: Beat<ReactNode>[]}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const active = beats[index];
  const previous = beats[index - 1];
  const fade = index === 0 ? 1 : progress(frame, active.start);
  return <>
    {previous && fade < 1 &&
      <div className="missing-square-heading" style={{opacity: 1 - fade}}>{previous.value}</div>}
    <div className="missing-square-heading" style={{opacity: fade}}>{active.value}</div>
  </>;
}

function direction(eye: Point, target: Point | null): Point {
  if (!target) return {x: 0, y: 0};
  const x = 1.7 * (target.x - eye.x);
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, eye: Point, beats: Beat<Point | null>[]): Point {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const active = beats[index];
  const from = direction(eye, beats[index - 1]?.value ?? null);
  const to = direction(eye, active.value);
  const amount = progress(frame, active.start, 13);
  return {x: mix(from.x, to.x, amount), y: mix(from.y, to.y, amount)};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const outroCue = c['follow-outro'];
  const outroStart = outroCue - 26;
  const outro = progress(frame, outroStart, 26);
  const thinking = progress(frame, c.question, 18) * (1 - progress(frame, c.edge, 20));
  const x = mix(540 - 100 * thinking, 540, outro);
  const top = mix(330, 710, outro);
  const width = mix(202, 438, outro);
  const eye = {x: x - .04 * width, y: top + .28 * width};

  const gaze = gazeAt(frame, eye, [
    {start: 0, value: {x: 535, y: 920}},
    {start: c.slide, value: {x: 720, y: 820}},
    {start: c.slide + 42, value: {x: 465, y: 930}},
    {start: c.hole, value: {x: 755, y: 1100}},
    {start: c.question, value: null},
    {start: c.edge, value: {x: 650, y: 860}},
    {start: c.coral, value: {x: 388, y: 990}},
    {start: c.blue, value: {x: 696, y: 1020}},
    {start: c.bend, value: {x: 510, y: 830}},
    {start: c.reverse, value: {x: 600, y: 1070}},
    {start: c.first, value: {x: 710, y: 840}},
    {start: c.second, value: {x: 665, y: 1125}},
    {start: c.empty, value: {x: 740, y: 1115}},
    {start: c.conclude, value: {x: 536, y: 1383}},
    {start: outroStart, value: null},
  ]);
  const mood = frame >= c.empty ? 'happy' : frame < c.edge ? 'curious' : 'idle';
  const blink = Math.max(0,
    1 - Math.abs((frame / timeline.fps + .45) % 4.6 - 4.36) / .105,
    1 - Math.abs(frame - (c['follow-think'] + 11)) / 4);
  const emphasis = Math.max(...[c.hole, c.steeper, c.empty, outroCue].map((start) =>
    Math.sin(Math.PI * progress(frame, start, 25))));

  return <AbsoluteFill className="missing-square">
    <div className="missing-square-brand">ScienceVisualized</div>
    {outro < 1 && <AbsoluteFill style={{opacity: 1 - outro}}>
      <Diagram/>
      <Heading frame={frame} beats={[
        {start: 0, value: <>Where did the extra<br/><span>square come from?</span></>},
        {start: c.edge, value: <>Look at <span>the long edge</span></>},
        {start: c.count, value: <>Count the <span>open spaces</span></>},
        {start: c.empty, value: <>One square <span>stays empty</span></>},
      ]}/>
      <div className="missing-square-result" style={{opacity: progress(frame, c.empty + 8)}}>
        16 − 15 = <span>1</span>
      </div>
    </AbsoluteFill>}
    <div className="missing-square-sigma" style={{left: x, top, width}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={c['follow-think']} left={558} centerY={435}/>
    <SigmaFollow variant="pop" cueFrame={outroCue} left={754} centerY={960}/>
    <Captions timeline={timeline} className="missing-square-captions"/>
  </AbsoluteFill>;
}
