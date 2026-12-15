import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

type Point = {x: number; y: number};
type Focus = {start: number; target: Point | null; actorX: number};

const actorTop = 338;
const actorWidth = 204;
const smooth = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

function progress(frame: number, start: number, duration: number) {
  return interpolate(frame, [start, start + duration], [0, 1], smooth);
}

function direction(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = 2 * (target.x - eye.x);
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function look(frame: number, beats: Focus[]) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const current = beats[index];
  const previous = beats[index - 1] ?? current;
  const move = progress(frame, current.start, 24);
  const actorX = previous.actorX + (current.actorX - previous.actorX) * move;
  const eye = {x: actorX + (73.5 - 80) * actorWidth / 160, y: actorTop + 45 * actorWidth / 160};
  const from = direction(previous.target, eye);
  const to = direction(current.target, eye);
  const glance = progress(frame, current.start, 12);

  return {actorX, gaze: {x: from.x + (to.x - from.x) * glance, y: from.y + (to.y - from.y) * glance}};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const {actorX, gaze} = look(frame, [
    {start: 0, target: {x: 460, y: 800}, actorX: 540},
    {start: c.touch, target: {x: 540, y: 800}, actorX: 492},
    {start: c.reshape - 55, target: null, actorX: 540},
    {start: c.reshape, target: {x: 540, y: 920}, actorX: 540},
    {start: c.center, target: {x: 540, y: 928}, actorX: 485},
    {start: c['right-angle'], target: {x: 552, y: 811}, actorX: 485},
    {start: c['outer-radius'], target: {x: 641, y: 864}, actorX: 485},
    {start: c.squares, target: {x: 540, y: 1252}, actorX: 540},
    {start: c.subtract, target: {x: 540, y: 1252}, actorX: 540},
    {start: c.collapse, target: {x: 540, y: 800}, actorX: 590},
    {start: c.result, target: {x: 540, y: 1155}, actorX: 540},
    {start: c.result + timeline.fps, target: null, actorX: 540},
  ]);
  const mood = frame >= c.result ? 'happy' : frame < c.center ? 'curious' : 'idle';
  const emphasis = Math.max(...[c.touch, c['right-angle'], c.collapse, c.result].map((start) =>
    Math.sin(Math.PI * progress(frame, start, 21)),
  ));
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (c.reshape - 8)) / 4);

  return <AbsoluteFill className="chord-ring">
    <div className="chord-ring-brand">ScienceVisualized</div>
    <div className="chord-ring-heading">How much <span>gold?</span></div>
    <Diagram/>
    <div className="chord-ring-sigma" style={{left: actorX, top: actorTop, width: actorWidth}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <Captions timeline={timeline} className="chord-ring-captions"/>
  </AbsoluteFill>;
}
