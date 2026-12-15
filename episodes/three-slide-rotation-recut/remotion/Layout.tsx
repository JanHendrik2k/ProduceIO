import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {ReactNode} from 'react';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const tween = {easing: Easing.out(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const reveal = (frame: number, cue: number, frames = 12) => interpolate(frame, [cue, cue + frames], [0, 1], tween);

function Moves({frame, starts}: {frame: number; starts: number[]}) {
  const active = starts.findLastIndex((start) => frame >= start);
  return <div className="rct-moves">
    {['Rows', 'Columns', 'Rows'].map((move, index) => <div key={index}
      className={'rct-move' + (index <= active ? ' rct-move-done' : '')}>
      <span>{index === 1 ? '↕' : '↔'}</span><b>{move}</b>
    </div>)}
  </div>;
}

function Cross({children, progress}: {children: ReactNode; progress: number}) {
  return <span className="rct-cross">{children}<i style={{transform: 'scaleX(' + progress + ')'}}/></span>;
}

function Formula({frame, start, label, children}: {frame: number; start: number; label: string; children: ReactNode}) {
  const fade = reveal(frame, start);
  return <div className="rct-formula" style={{opacity: fade, transform: 'translateY(' + (10 * (1 - fade)) + 'px)'}}>
    <div className="rct-formula-label">{label}</div><div className="rct-expression">{children}</div>
  </div>;
}

function Proof({frame, timeline}: {frame: number; timeline: Timeline}) {
  const c = timeline.cues;
  if (frame < c.sideways) return null;
  if (frame >= c.land) {
    return <Formula frame={frame} start={c.land} label="A QUARTER TURN">
      (<span className="rct-x">x</span>, <span className="rct-y">y</span>) <span className="rct-gold">→</span> (−<span className="rct-y">y</span>, <span className="rct-x">x</span>)
    </Formula>;
  }
  if (frame >= c['last-move']) {
    const strike = reveal(frame, c['cancel-x'], 14);
    return <Formula frame={frame} start={c['last-move']} label="NEW HORIZONTAL POSITION">
      (<Cross progress={strike}><span className="rct-x">x</span></Cross> − <span className="rct-y">y</span>)
      <Cross progress={strike}> − <span className="rct-x">x</span></Cross>
      <span className="rct-gold" style={{opacity: reveal(frame, c['cancel-x'] + 12)}}> = −y</span>
    </Formula>;
  }
  if (frame >= c.vertical) {
    const strike = reveal(frame, c['cancel-y'], 14);
    return <Formula frame={frame} start={c.vertical} label="NEW HEIGHT">
      <Cross progress={strike}><span className="rct-y">y</span></Cross>
      {' + ('}<span className="rct-x">x</span>
      <Cross progress={strike}> − <span className="rct-y">y</span></Cross>{')'}
      <span className="rct-gold" style={{opacity: reveal(frame, c['height-x'])}}> = x</span>
    </Formula>;
  }
  if (frame >= c.column) {
    return <Formula frame={frame} start={c.column} label="THE MIDDLE SLIDE ADDS">
      <span className="rct-x">{frame < c['first-move'] ? 'Current horizontal position' : 'x − y'}</span>
    </Formula>;
  }
  if (frame >= c['jump-value']) {
    return <Formula frame={frame} start={c['jump-value']} label="CHANGE IN HEIGHT">
      <span className="rct-x">x</span> − <span className="rct-y">y</span>
    </Formula>;
  }
  if (frame >= c.variables) {
    return <Formula frame={frame} start={c.variables} label="START HEIGHT → TARGET HEIGHT">
      <span className="rct-y">y</span> <span className="rct-gold">→</span> <span className="rct-x">x</span>
    </Formula>;
  }
  return <Formula frame={frame} start={c.sideways} label="THE LAST SLIDE"><span className="rct-x">↔</span> Same height</Formula>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue])!;
  const opening = shot.id === 'hook';
  const final = frame >= c['thirty-seven'] + 4;
  const heading = final ? ['37° turn.', 'Same three slides.'] : shot.title.split('\n');
  const start = c.same;
  const len = Math.floor((c['thirty-seven'] + 4 - start) / 3);
  return <AbsoluteFill className="rotation-recut">
    <div className="rct-logo"><b>↗</b> NOVA</div>
    <h1 className={(opening || final ? 'rct-head rct-hero' : 'rct-head')}
      style={{opacity: opening ? 1 : .63 + .37 * reveal(frame, final ? c['thirty-seven'] + 4 : c[shot.cue], 9)}}>
      {heading.map((line) => <span key={line}>{line}</span>)}
    </h1>
    <Diagram/>
    <div className="rct-detail">
      {opening && <Moves frame={frame} starts={[0, 25, 51]}/>}
      {shot.id === 'rows' && <div className="rct-rows" style={{opacity: reveal(frame, c.higher)}}>
        <span><b>←</b> Higher</span><span><b>•</b> Center</span><span><b>→</b> Lower</span>
      </div>}
      {frame >= c.sideways && frame < c.every && <Proof frame={frame} timeline={timeline}/>}
      {shot.id === 'all' && <Moves frame={frame} starts={[c.every + 12, c.every + 25, c.every + 38]}/>}
      {shot.id === 'final' && <Moves frame={frame} starts={[start, start + len, start + 2 * len]}/>}
    </div>
    <Captions timeline={timeline} className="rct-caption"/>
  </AbsoluteFill>;
}
