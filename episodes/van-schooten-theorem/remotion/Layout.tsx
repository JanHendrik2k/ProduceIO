import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

type Point = {x: number; y: number};
type Beat<T> = {frame: number; value: T};

const ease = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;
const fade = (frame: number, start: number, duration = 18) =>
  interpolate(frame, [start, start + duration], [0, 1], ease);
const mix = (from: number, to: number, amount: number) => from + (to - from) * amount;

function CueText({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex((beat) => frame >= beat.frame);
  const current = beats[index];
  const prior = beats[index - 1];
  const amount = index === 0 ? 1 : fade(frame, current.frame);
  return <>
    {prior && amount < 1 && <div className={className} style={{opacity: 1 - amount}}>{prior.value}</div>}
    <div className={className} style={{opacity: amount}}>{current.value}</div>
  </>;
}

function lookAt(eye: Point, target: Point | null): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - eye.x) * 1.8;
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, eye: Point, beats: Beat<Point | null>[]) {
  const index = beats.findLastIndex((beat) => frame >= beat.frame);
  const current = beats[index];
  const from = lookAt(eye, beats[index - 1]?.value ?? null);
  const to = lookAt(eye, current.value);
  const progress = fade(frame, current.frame, 12);
  return {x: mix(from.x, to.x, progress), y: mix(from.y, to.y, progress)};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const cue = timeline.cues;
  const outroCue = cue['follow-outro'];
  const outroStart = outroCue - 24;
  const outro = fade(frame, outroStart, 24);
  const thinking = fade(frame, cue.question, 20) * (1 - fade(frame, cue.reveal, 22));
  const sigma = {x: mix(540 - 96 * thinking, 540, outro), top: mix(330, 709, outro), width: mix(205, 452, outro)};
  const eyes = {x: sigma.x - .04 * sigma.width, y: sigma.top + .28 * sigma.width};
  const gaze = gazeAt(frame, eyes, [
    {frame: 0, value: {x: 550, y: 940}},
    {frame: cue.slide, value: {x: 400, y: 1175}},
    {frame: cue.slide + 54, value: {x: 660, y: 1200}},
    {frame: cue.slide + 97, value: {x: 593, y: 1250}},
    {frame: cue.question, value: null},
    {frame: cue.reveal, value: {x: 555, y: 1260}},
    {frame: cue.names, value: {x: 570, y: 965}},
    {frame: cue.copy, value: {x: 420, y: 935}},
    {frame: cue.rotate, value: {x: 335, y: 1040}},
    {frame: cue.land, value: {x: 710, y: 1090}},
    {frame: cue.equilateral, value: {x: 400, y: 1180}},
    {frame: cue['circle-angle'], value: {x: 715, y: 795}},
    {frame: cue['half-angle'], value: {x: 590, y: 1135}},
    {frame: cue.straight, value: {x: 555, y: 1240}},
    {frame: cue.sum, value: {x: 560, y: 1380}},
    {frame: outroStart, value: null},
  ]);
  const seconds = frame / timeline.fps;
  const blink = Math.max(0, 1 - Math.abs((seconds + .42) % 4.7 - 4.35) / .095,
    1 - Math.abs(frame - (cue['follow-think'] + 12)) / 4);
  const emphasis = Math.max(...[cue.reveal, cue.land, cue.straight, outroCue].map((start) =>
    Math.sin(Math.PI * fade(frame, start, 25))));
  const mood = frame >= cue.sum || (frame >= cue.reveal && frame < cue.copy) ? 'happy'
    : frame < cue.reveal ? 'curious' : 'idle';

  return <AbsoluteFill className="schooten-episode">
    <div className="schooten-brand">ScienceVisualized</div>
    {outro < 1 && <AbsoluteFill style={{opacity: 1 - outro}}>
      <Diagram/>
      <CueText frame={frame} className="schooten-heading" beats={[
        {frame: 0, value: <>Can two strings<br/><span className="schooten-mint">equal one?</span></>},
        {frame: cue.copy, value: <>Turn a copy <span className="schooten-mint">60°</span></>},
        {frame: cue.equilateral, value: <>Match the <span className="schooten-blue">blue lengths</span></>},
        {frame: cue['circle-angle'], value: <>Read the arc<br/><span className="schooten-mint">to find the angle</span></>},
        {frame: cue.straight, value: <>The pieces <span className="schooten-mint">line up</span></>},
        {frame: cue.sum, value: <>Van Schooten’s theorem</>},
      ]}/>
      <CueText frame={frame} className="schooten-equation" beats={[
        {frame: 0, value: null},
        {frame: cue.reveal, value: <><span className="schooten-gold">Longest</span> = <span className="schooten-blue">blue</span> + <span className="schooten-pink">pink</span></>},
        {frame: cue.copy, value: null},
        {frame: cue.blue, value: <span className="schooten-blue">PP′ = PB</span>},
        {frame: cue['circle-angle'], value: <>Two of three equal arcs</>},
        {frame: cue['half-angle'], value: <>240° ÷ 2 = <span className="schooten-mint">120°</span></>},
        {frame: cue.straight, value: <>60° + 120° = <span className="schooten-mint">180°</span></>},
        {frame: cue.sum, value: <><span className="schooten-gold">PA</span> = <span className="schooten-blue">PB</span> + <span className="schooten-pink">PC</span></>},
      ]}/>
    </AbsoluteFill>}
    <div className="schooten-sigma" style={{left: sigma.x, top: sigma.top, width: sigma.width}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cue['follow-think']} left={572} centerY={431}/>
    <SigmaFollow variant="pop" cueFrame={outroCue} left={746} centerY={963}/>
    <Captions timeline={timeline} className="schooten-captions"/>
  </AbsoluteFill>;
}
