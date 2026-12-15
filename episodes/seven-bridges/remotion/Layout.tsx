import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};
type Cues = Timeline['cues'];

const ease = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const fade = (frame: number, start: number, duration = 16) =>
  interpolate(frame, [start, start + duration], [0, 1], ease);

const mix = (from: number, to: number, amount: number) => from + (to - from) * amount;

function Transition({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const active = beats[index];
  const previous = beats[index - 1];
  const amount = index === 0 ? 1 : fade(frame, active.start);

  return <>
    {previous && amount < 1 && <div className={className} style={{
      opacity: 1 - amount, transform: `translateY(${-10 * amount}px)`,
    }}>{previous.content}</div>}
    <div className={className} style={{
      opacity: amount, transform: `translateY(${10 * (1 - amount)}px)`,
    }}>{active.content}</div>
  </>;
}

function Heading({frame, cues}: {frame: number; cues: Cues}) {
  return <Transition frame={frame} className="bridges-heading" beats={[
    {start: 0, content: <>Can you cross<br/><span className="bridges-mint">all seven bridges?</span></>},
    {start: cues.graph, content: <>Keep the<br/>connections</>},
    {start: cues.pair, content: <>Crossings<br/>come in pairs</>},
    {start: cues.start, content: <>Start and finish</>},
    {start: cues.count, content: <>Count the bridges</>},
    {start: cues.impossible, content: <>No route works</>},
  ]}/>;
}

function Readout({frame, cues}: {frame: number; cues: Cues}) {
  return <Transition frame={frame} className="bridges-readout" beats={[
    {start: 0, content: <>Königsberg</>},
    {start: cues.stranded, content: <><span className="bridges-mint">6 crossed</span><span
      className="bridges-readout-dot">·</span><span className="bridges-gold">1 left</span></>},
    {start: cues.graph, content: null},
    {start: cues.odd, content: <span className="bridges-gold">4 odd regions</span>},
    {start: cues.impossible, content: <><span className="bridges-gold">4 odd regions</span><span
      className="bridges-readout-dot">·</span><span>2 endpoints</span></>},
  ]}/>;
}

function lookAt(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - eye.x) * 1.7;
  const y = target.y - eye.y;
  const distance = Math.max(1, Math.hypot(x, y));
  return {x: x / distance, y: y / distance};
}

function narratorGaze(frame: number, cues: Cues, eye: Point, outroStart: number) {
  const beats: Beat<Point | null>[] = [
    {start: 0, content: null},
    {start: 10, content: {x: 550, y: 900}},
    {start: cues.attempt, content: {x: 475, y: 700}},
    {start: cues.stranded, content: {x: 585, y: 915}},
    {start: cues.predict, content: null},
    {start: cues.graph, content: {x: 540, y: 910}},
    {start: cues.pair, content: {x: 375, y: 910}},
    {start: cues.depart, content: {x: 700, y: 910}},
    {start: cues.start, content: {x: 330, y: 890}},
    {start: cues.finish, content: {x: 740, y: 890}},
    {start: cues.count, content: {x: 540, y: 915}},
    {start: cues.five, content: {x: 365, y: 915}},
    {start: cues.three, content: {x: 795, y: 915}},
    {start: cues.odd, content: {x: 540, y: 915}},
    {start: cues.impossible, content: null},
    {start: outroStart, content: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const from = lookAt(beats[index - 1]?.content ?? null, eye);
  const to = lookAt(beat.content, eye);
  const amount = fade(frame, beat.start, 13);
  return {x: mix(from.x, to.x, amount), y: mix(from.y, to.y, amount)};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const cues = timeline.cues;
  const outroCue = cues['follow-outro'];
  const outroStart = outroCue - 22;
  const outro = fade(frame, outroStart, 22);
  const actor = {x: 540, top: mix(330, 672, outro), width: mix(210, 450, outro)};
  const eye = {x: actor.x - .04 * actor.width, y: actor.top + .28 * actor.width};
  const mood = frame >= cues.odd ? 'happy'
    : frame < cues.attempt || (frame >= cues.stranded && frame < cues.graph) ? 'curious' : 'idle';
  const emphasis = Math.max(...[cues.stranded, cues.depart, cues.odd, outroCue].map((cue) =>
    Math.sin(Math.PI * fade(frame, cue, 20)),
  ));
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (cues['follow-mid'] + 9)) / 4);

  return <AbsoluteFill className="bridges-episode">
    <div className="bridges-brand">ScienceVisualized</div>
    {outro < 1 && <AbsoluteFill style={{opacity: 1 - outro}}>
      <Diagram/>
      <Heading frame={frame} cues={cues}/>
      <Readout frame={frame} cues={cues}/>
    </AbsoluteFill>}
    <div className="bridges-sigma" style={{left: actor.x, top: actor.top, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={narratorGaze(frame, cues, eye, outroStart)}
        mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-mid']} left={622} centerY={430}/>
    <SigmaFollow variant="pop" cueFrame={outroCue} left={682} centerY={915}/>
    <Captions timeline={timeline} className="bridges-captions"/>
  </AbsoluteFill>;
}
