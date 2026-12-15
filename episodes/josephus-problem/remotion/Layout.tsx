import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const tween = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

type Cues = Timeline['cues'];
type Point = {x: number; y: number};
type Beat<T> = {at: number; value: T};

function fade(frame: number, start: number, duration = 12) {
  return interpolate(frame, [start, start + duration], [0, 1], tween);
}

function CueText({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex(({at}) => frame >= at);
  const current = beats[index];
  const previous = beats[index - 1];
  const change = current ? (current.at === 0 ? 1 : fade(frame, current.at)) : 0;
  return <>
    {previous && change < 1 && <div className={className} style={{
      opacity: 1 - change, translate: `0 ${-8 * change}px`,
    }}>{previous.value}</div>}
    {current && <div className={className} style={{
      opacity: change, translate: `0 ${8 * (1 - change)}px`,
    }}>{current.value}</div>}
  </>;
}

function Heading({frame, cues: c}: {frame: number; cues: Cues}) {
  return <CueText frame={frame} className="josephus-heading" beats={[
    {at: 0, value: <span className="josephus-heading-hook">Which light<br/><span>stays on?</span></span>},
    {at: c.eight, value: <span className="josephus-heading-single">Try <span>eight</span> lights</span>},
    {at: c.power, value: <span className="josephus-heading-single">Halve <span>to one</span></span>},
    {at: c.thirteen, value: <span className="josephus-heading-single">Back to <span>thirteen</span></span>},
    {at: c['same-game'], value: <span className="josephus-heading-single"><span>Eight lights</span> again</span>},
    {at: c.theorem, value: <span className="josephus-heading-single">The Josephus problem</span>},
  ]}/>;
}

function Readout({frame, cues: c}: {frame: number; cues: Cues}) {
  const two = fade(frame, c['halve-two'] + 34);
  const one = fade(frame, c['halve-one'] + 36);
  const counts = [[4, 1], [2, two], [1, one]];
  const firstLap = fade(frame, c.four) * (1 - fade(frame, c.thirteen));
  const trimmed = fade(frame, c['next-eleven']) * (1 - fade(frame, c['prove-winner']));
  return <>
    {firstLap > 0 && <div className="josephus-readout josephus-halving" style={{opacity: firstLap}}>
      <span>8</span>
      {counts.map(([count, revealed], index) => <span key={count} className="josephus-step"
        style={{width: 108 * revealed, opacity: revealed}}>
        <span className="josephus-arrow">→</span>
        <span className={counts[index + 1]?.[1] ? undefined : 'josephus-mint'}>{count}</span>
      </span>)}
    </div>}
    {trimmed > 0 && <div className="josephus-readout" style={{opacity: trimmed}}>
      <span>13</span> <span className="josephus-arrow">−</span>
      <span className="josephus-warm">5</span> <span className="josephus-arrow">=</span>
      <span className="josephus-mint">8</span>
    </div>}
  </>;
}

function direction(target: Point | null): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - 531) * 2;
  const y = target.y - 447;
  const norm = Math.hypot(x, y);
  return {x: x / norm, y: y / norm};
}

function gazeAt(frame: number, c: Cues, closing: number): Point {
  const beats: Beat<Point | null>[] = [
    {at: 0, value: {x: 540, y: 685}},
    {at: c['off-two'], value: {x: 680, y: 720}},
    {at: c.clockwise, value: {x: 810, y: 820}},
    {at: c.wrap, value: {x: 400, y: 720}},
    {at: c.predict, value: null},
    {at: c.eight, value: {x: 540, y: 685}},
    {at: c.even, value: {x: 752, y: 775}},
    {at: c.four, value: {x: 540, y: 985}},
    {at: c['return-one'], value: {x: 540, y: 685}},
    {at: c['halve-two'], value: {x: 450, y: 890}},
    {at: c['first-wins'], value: {x: 540, y: 985}},
    {at: c.thirteen, value: {x: 540, y: 685}},
    {at: c['five-switches'], value: {x: 790, y: 895}},
    {at: c['next-eleven'], value: {x: 242, y: 951}},
    {at: c['close-gaps'], value: {x: 440, y: 777}},
    {at: c['same-game'], value: {x: 540, y: 685}},
    {at: c['prove-winner'], value: {x: 540, y: 985}},
    {at: c.theorem, value: null},
  ];
  const index = beats.findLastIndex(({at}) => frame >= at);
  const current = beats[index];
  const origin = direction(index > 0 ? beats[index - 1].value : current.value);
  const target = direction(current.value);
  const mix = fade(frame, current.at);
  return {
    x: (origin.x + (target.x - origin.x) * mix) * (1 - closing),
    y: (origin.y + (target.y - origin.y) * mix) * (1 - closing),
  };
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const outroCue = c['follow-outro'];
  const closing = fade(frame, outroCue - 15, 18);
  const actor = {y: 497 + 463 * closing, width: 206 + 264 * closing};
  const seconds = frame / timeline.fps;
  const blink = Math.max(0, 1 - Math.abs((seconds + .8) % 3.9 - 3.7) / .105,
    1 - Math.abs(frame - (c['follow-mid'] + 10)) / 4);
  const emphasis = Math.max(...[c['keep-one'], c['first-wins'], c['next-eleven'], c['prove-winner'], outroCue]
    .map((cue) => Math.sin(Math.PI * fade(frame, cue, 23))));
  const mood = frame >= c['prove-winner'] ||
    (frame >= c['first-wins'] && frame < c.thirteen) ? 'happy'
    : frame < c['keep-one'] || (frame >= c.predict && frame < c.eight) ? 'curious' : 'idle';

  return <AbsoluteFill className="josephus">
    <div className="josephus-brand">ScienceVisualized</div>
    {closing < 1 && <AbsoluteFill style={{opacity: 1 - closing}}>
      <Diagram/>
      <Heading frame={frame} cues={c}/>
      <Readout frame={frame} cues={c}/>
    </AbsoluteFill>}
    <div className="josephus-outro-glow" style={{opacity: closing}}/>
    <div className="josephus-sigma" style={{top: actor.y, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={gazeAt(frame, c, closing)}
        mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={c['follow-mid']} left={618} centerY={actor.y}/>
    <SigmaFollow variant="pop" cueFrame={outroCue} left={706} centerY={actor.y}/>
    <Captions timeline={timeline} className="josephus-captions"/>
  </AbsoluteFill>;
}
