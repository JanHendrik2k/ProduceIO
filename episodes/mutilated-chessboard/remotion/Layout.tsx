import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const tween = {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
  easing: Easing.inOut(Easing.cubic),
} as const;

type Point = {x: number; y: number};
type Gaze = {at: number; target: Point | null};

function lookAt(target: Point | null) {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - 533) * 2.4;
  const y = target.y - 415;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, beats: Gaze[]) {
  const index = beats.findLastIndex(({at}) => frame >= at);
  const previous = lookAt(beats[index - 1]?.target ?? null);
  const {at, target} = beats[index];
  const next = lookAt(target);
  const mix = interpolate(frame, [at, at + 9], [0, 1], tween);
  return {x: previous.x + (next.x - previous.x) * mix, y: previous.y + (next.y - previous.y) * mix};
}

function reaction(frame: number, start: number) {
  const phase = Math.max(0, Math.min(1, (frame - start) / 23));
  return Math.sin(phase * Math.PI);
}

function enter(frame: number, start: number, duration = 10) {
  const opacity = interpolate(frame, [start, start + duration], [0, 1], tween);
  return {opacity, transform: 'translateY(' + (1 - opacity) * 8 + 'px)'};
}

function ColorCount({gold, blue}: {gold: number; blue: number}) {
  return <div className="chessboard-color-count">
    <span className="chessboard-gold">{gold} gold</span>
    <span className="chessboard-operator">+</span>
    <span className="chessboard-blue">{blue} blue</span>
  </div>;
}

function TileRule({orientation}: {orientation: string}) {
  return <>
    <span className="chessboard-readout-context">{orientation}</span>
    <ColorCount gold={1} blue={1}/>
  </>;
}

function Facts({frame, cues}: {frame: number; cues: LayoutProps['timeline']['cues']}) {
  const facts: {at: number; text: ReactNode}[] = [
    {at: cues.open, text: null},
    {at: cues.count, text: <>62 squares <span className="chessboard-operator">÷</span> 2 <span className="chessboard-operator">=</span> 31 dominoes</>},
    {at: cues.reveal, text: null},
    {at: cues.corners, text: <>Both missing corners were <span className="chessboard-gold">gold</span></>},
    {at: cues.across, text: <span className="chessboard-readout-context">Across a row</span>},
    {at: cues['gold-square'], text: <><span className="chessboard-readout-context">Across a row</span><span className="chessboard-gold">1 gold</span></>},
    {at: cues['blue-square'], text: <TileRule orientation="Across a row"/>},
    {at: cues.down, text: <TileRule orientation="Down a column"/>},
    {at: cues['one-each'], text: <TileRule orientation="Every domino"/>},
    {at: cues['full-count'], text: <ColorCount gold={32} blue={32}/>},
    {at: cues.subtract, text: <ColorCount gold={30} blue={32}/>},
    {at: cues.leftover, text: <>At least <span className="chessboard-blue">2 blue squares</span> left over</>},
    {at: cues.switch, text: null},
    {at: cues.different, text: <TileRule orientation="Corners removed"/>},
    {at: cues.tile, text: null},
    {at: cues.close, text: null},
  ];
  const active = facts.findLast(({at}) => frame >= at);
  return active?.text && <div className="chessboard-readout" style={enter(frame, active.at)}>{active.text}</div>;
}

function Comparison({frame, start}: {frame: number; start: number}) {
  if (frame < start) return null;
  return <div className="chessboard-comparison" style={enter(frame, start, 12)}>
    <div className="chessboard-comparison-side">
      <div>Opposite corners</div>
      <strong className="chessboard-gold">No tiling</strong>
    </div>
    <div className="chessboard-comparison-side">
      <div>Same row</div>
      <strong className="chessboard-success">31 dominoes fit</strong>
    </div>
  </div>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue])!;
  const titleStart = shot.cue === 'count' ? c.open : c[shot.cue];
  const gaze = gazeAt(frame, [
    {at: c.open, target: {x: 540, y: 935}},
    {at: c.remove, target: {x: 239, y: 634}},
    {at: c.remove + 22, target: {x: 841, y: 1236}},
    {at: c.question, target: null},
    {at: c.count, target: {x: 540, y: 1260}},
    {at: c['try-tiles'], target: {x: 408, y: 634}},
    {at: c['try-tiles'] + 36, target: {x: 667, y: 634}},
    {at: c['turn-try'], target: {x: 841, y: 677}},
    {at: c.predict, target: null},
    {at: c.reveal, target: {x: 540, y: 935}},
    {at: c.corners, target: {x: 239, y: 634}},
    {at: c.corners + 30, target: {x: 841, y: 1236}},
    {at: c.across, target: {x: 540, y: 892}},
    {at: c['gold-square'], target: {x: 497, y: 892}},
    {at: c['blue-square'], target: {x: 583, y: 892}},
    {at: c.down, target: {x: 497, y: 935}},
    {at: c['one-each'], target: null},
    {at: c['full-count'], target: {x: 540, y: 935}},
    {at: c.subtract, target: {x: 239, y: 634}},
    {at: c.pair, target: {x: 540, y: 935}},
    {at: c.leftover, target: {x: 325, y: 634}},
    {at: c.leftover + 26, target: {x: 755, y: 1236}},
    {at: c.switch, target: {x: 841, y: 1236}},
    {at: c.switch + 27, target: {x: 841, y: 634}},
    {at: c.different, target: {x: 540, y: 634}},
    {at: c.tile, target: {x: 540, y: 935}},
    {at: c.close, target: {x: 313, y: 935}},
    {at: c.close + 33, target: {x: 767, y: 935}},
    {at: c.close + 61, target: null},
  ]);
  const blinkPhase = (frame / timeline.fps + 0.8) % 3.9;
  const defaultBlink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / 0.105);
  const quizBlink = Math.max(0, 1 - Math.abs(frame - (c.reveal - 15)) / 5);
  const blink = frame >= c.predict && frame < c.reveal ? quizBlink : defaultBlink;
  const emphasis = Math.max(reaction(frame, c.reveal), reaction(frame, c.leftover), reaction(frame, c.close));
  const mood = frame >= c.tile ? 'happy'
    : frame < c.reveal || (frame >= c.subtract && frame < c.switch) ? 'curious' : 'idle';

  return <AbsoluteFill className="chessboard-episode">
    <Diagram/>
    <header className="chessboard-header">
      <div className="chessboard-brand">ScienceVisualized</div>
      <div className="chessboard-title" style={titleStart === 0 ? undefined : enter(frame, titleStart)}>{shot.title}</div>
    </header>
    <div className="chessboard-narrator">
      <SigmaNarrator timeline={timeline} gaze={gaze} blink={blink} mood={mood} emphasis={emphasis}/>
    </div>
    <Facts frame={frame} cues={c}/>
    <Comparison frame={frame} start={c.close + 22}/>
    <Captions timeline={timeline} className="chessboard-captions"/>
  </AbsoluteFill>;
}
