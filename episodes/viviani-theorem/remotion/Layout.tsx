import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const motion = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const shotLines: Record<string, [string, string?]> = {
  opening: ['Move the dot.'],
  prediction: ['Bigger, smaller,', 'or the same?'],
  answer: ['The total', 'stays fixed.'],
  proof: ['Why does', 'it work?'],
  areas: ['The areas', 'add up.'],
  closing: ['Viviani’s', 'theorem'],
};

const fade = (frame: number, cue: number, duration = 14) =>
  interpolate(frame, [cue, cue + duration], [0, 1], motion);

type Gaze = {x: number; y: number};
const viewer: Gaze = {x: 0, y: 0};
const centeredDot: Gaze = {x: -.58, y: .86};
const dot: Gaze = {x: -.76, y: .69};
const stack: Gaze = {x: .20, y: .98};
const equation: Gaze = {x: -.38, y: .92};

function moveGaze(frame: number, beats: {start: number; target: Gaze}[]) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const {start, target} = beats[index];
  const previous = beats[index - 1]?.target ?? target;
  const change = fade(frame, start, 13);
  return {
    x: previous.x + (target.x - previous.x) * change,
    y: previous.y + (target.y - previous.y) * change,
  };
}

const D1 = () => <span className="viviani-gold">d₁</span>;
const D2 = () => <span className="viviani-lavender">d₂</span>;
const D3 = () => <span className="viviani-blue">d₃</span>;

function Distances() {
  return <><D1/><span> + </span><D2/><span> + </span><D3/></>;
}

function Formula({frame, cues: c}: {frame: number; cues: Record<string, number>}) {
  let expression: ReactNode;
  let start: number;
  let stop: number | undefined;
  if (frame >= c.cancel + 22) {
    expression = <><Distances/><span> = </span><span>H</span></>;
    start = c.cancel + 22;
  } else if (frame >= c['sum-areas']) {
    const cancelling = frame >= c.cancel;
    const factorClass = cancelling ? 'viviani-factor viviani-cancelled' : 'viviani-factor';
    expression = <>
      <span className={factorClass}>½s</span><span>(</span><Distances/><span>)</span>
      <span style={{opacity: fade(frame, c['big-area'], 15)}}>
        <span> = </span><span className={factorClass}>½s</span><span>H</span>
      </span>
    </>;
    start = c['sum-areas'];
    stop = c.cancel + 12;
  } else if (frame >= c['each-area']) {
    expression = <span className="viviani-pieces">
      <span><span className="viviani-factor">½s</span><D1/></span>
      <span><span className="viviani-factor">½s</span><D2/></span>
      <span><span className="viviani-factor">½s</span><D3/></span>
    </span>;
    start = c['each-area'];
    stop = c['sum-areas'] - 9;
  } else if (frame >= c.height && frame < c.why) {
    expression = <><Distances/><span> = </span><span>H</span></>;
    start = c.height;
    stop = c.why - 10;
  } else {
    return null;
  }
  const opacity = fade(frame, start) * (stop === undefined ? 1 : 1 - fade(frame, stop, 10));
  return <div className="viviani-formula" style={{opacity}}>{expression}</div>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue]) ?? timeline.shots[0];
  const [firstLine, secondLine] = shotLines[shot.id];
  const headingIn = shot.cue === 'open' ? 1 : fade(frame, c[shot.cue], 11);
  const gaze = moveGaze(frame, [
    {start: 0, target: centeredDot},
    {start: c.question, target: viewer},
    {start: c.reveal, target: centeredDot},
    {start: c.stack, target: stack},
    {start: c['move-again'], target: dot},
    {start: c.why, target: viewer},
    {start: c.connect, target: dot},
    {start: c['each-area'], target: equation},
    {start: c['big-area'], target: stack},
    {start: c.cancel, target: equation},
    {start: c.theorem, target: viewer},
    {start: c.recap, target: dot},
  ]);
  const blinkCenters = [c.slide + 54, c.predict + 38, c['move-again'] + 79, c.bases + 54, c.recap + 79];
  const blink = Math.max(0, ...blinkCenters.map((center) => 1 - Math.abs(frame - center) / 5));
  const emphasis = [c.reveal, c.cancel, c.theorem].reduce((maximum, cue) => {
    const pulse = Math.sin(Math.PI * interpolate(frame, [cue, cue + 22], [0, 1], motion));
    return Math.max(maximum, pulse);
  }, 0);
  const mood = shot.id === 'prediction' ? 'curious'
    : shot.id === 'answer' || shot.id === 'closing' ? 'happy' : 'idle';
  const stackHeight = (frame >= c.height && frame < c.why) || frame >= c.theorem;
  const heightCue = frame >= c.theorem ? c.theorem : c.height;

  return <AbsoluteFill className="viviani">
    <div className="viviani-brand">ScienceVisualized</div>
    <div className="viviani-title" style={{
      opacity: headingIn,
      transform: `translateY(${10 * (1 - headingIn)}px)`,
    }}>
      <div>{firstLine}</div>
      {secondLine && <div>{secondLine}</div>}
    </div>
    <Diagram timeline={timeline}/>
    {stackHeight && <div className="viviani-height" style={{
      opacity: fade(frame, heightCue, 17),
    }}>H</div>}
    <Formula frame={frame} cues={c}/>
    <div className="viviani-sigma">
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <Captions timeline={timeline} className="viviani-captions"/>
  </AbsoluteFill>;
}
