import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {ReactNode} from 'react';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const ease = {easing: Easing.out(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const enter = (frame: number, start: number, span = 14) => interpolate(frame, [start, start + span], [0, 1], ease);

function Track({active}: {active: number}) {
  return <div className="tsr-track">
    {['Row', 'Column', 'Row'].map((step, index) => <div key={index}
      className={'tsr-step ' + (index <= active ? 'is-lit' : '')}>
      <span>{index === 1 ? '↕' : '↔'}</span>{step}
    </div>)}
  </div>;
}

function Result({frame, cue, children}: {frame: number; cue: number; children: ReactNode}) {
  const progress = enter(frame, cue);
  return <div className="tsr-result" style={{
    opacity: progress, transform: 'translateY(' + (12 * (1 - progress)) + 'px)',
  }}>{children}</div>;
}

function Crossed({children, progress}: {children: ReactNode; progress: number}) {
  return <span className="tsr-crossed">
    {children}<i style={{transform: 'scaleX(' + progress + ')'}}/>
  </span>;
}

function ProofNote({timeline, frame, shot}: {timeline: Timeline; frame: number; shot: string}) {
  const cue = timeline.cues;
  if (shot === 'hook') {
    if (frame < cue.restriction) return null;
    if (frame < cue['demo-h']) {
      return <div className="tsr-note tsr-restriction" style={{opacity: enter(frame, cue.restriction)}}>
        <span>↔</span><span>↕</span><b>Only straight slides</b>
      </div>;
    }
    return <div className="tsr-note"><Track active={frame >= cue['demo-h2'] ? 2 : frame >= cue['demo-v'] ? 1 : 0} /></div>;
  }
  if (shot === 'mechanism') {
    return <div className="tsr-note">
      <div className="tsr-note-label" style={{opacity: enter(frame, cue.shear)}}>Horizontal shear</div>
      <div className="tsr-row-guide">
        <span style={{opacity: enter(frame, cue.high)}}><b>←</b> Upper rows</span>
        <span style={{opacity: enter(frame, cue.center)}}><b>•</b> Center row</span>
        <span style={{opacity: enter(frame, cue.low)}}><b>→</b> Lower rows</span>
      </div>
    </div>;
  }
  if (shot === 'pixel') {
    return <div className="tsr-note">
      <div className="tsr-note-label">Starting coordinates</div>
      <Result frame={frame} cue={cue.start}>
        (<span className="tsr-row">x</span>, <span className="tsr-column">y</span>)
      </Result>
    </div>;
  }
  if (shot === 'first') {
    return <div className="tsr-note">
      <div className="tsr-note-label tsr-row">Move along x</div>
      <Result frame={frame} cue={cue.subtract}>
        <span className="tsr-row">x₁</span> = <span className="tsr-row">x</span> − <span className="tsr-column">y</span>
      </Result>
    </div>;
  }
  if (shot === 'second') {
    return <div className="tsr-note">
      <div className="tsr-note-label tsr-column">Move along y</div>
      <Result frame={frame} cue={cue.add}>
        <span className="tsr-column">y₁</span> = {frame < cue['expand-y']
          ? <><span className="tsr-column">y</span> + <span className="tsr-row">x₁</span></>
          : <><Crossed progress={enter(frame, cue['cancel-y'])}><span className="tsr-column">y</span></Crossed>
        {' + ('}<span className="tsr-row">x</span><Crossed progress={enter(frame, cue['cancel-y'])}> − <span className="tsr-column">y</span></Crossed>{')'}
        <span className="tsr-simplified" style={{opacity: enter(frame, cue.height)}}> = <span className="tsr-row">x</span></span></>}
      </Result>
    </div>;
  }
  if (shot === 'last') {
    return <div className="tsr-note">
      <div className="tsr-note-label tsr-row">Move along x again</div>
      <Result frame={frame} cue={cue['last-move']}>
        <span className="tsr-row">x₂</span> = (<Crossed progress={enter(frame, cue['cancel-x'])}><span className="tsr-row">x</span></Crossed>
        {' − '}<span className="tsr-column">y</span>{')'}<Crossed progress={enter(frame, cue['cancel-x'])}> − <span className="tsr-row">x</span></Crossed>
        <span className="tsr-simplified" style={{opacity: enter(frame, cue.land)}}> = −<span className="tsr-column">y</span></span>
      </Result>
    </div>;
  }
  if (shot === 'angle') {
    return <div className="tsr-note">
      <div className="tsr-note-label">Quarter turn about the origin</div>
      <Result frame={frame} cue={cue.angle}>
        (<span className="tsr-row">x</span>, <span className="tsr-column">y</span>)
        <span className="tsr-map"> ⟶ </span>
        (−<span className="tsr-column">y</span>, <span className="tsr-row">x</span>)
      </Result>
    </div>;
  }
  const since = frame - cue.every;
  return <div className="tsr-note"><Track active={since >= 42 ? 2 : since >= 29 ? 1 : since >= 16 ? 0 : -1} /></div>;
}

function PixelReadout({timeline, frame}: {timeline: Timeline; frame: number}) {
  const c = timeline.cues;
  if (frame < c.start || frame >= c.every) return null;
  const moves = [c.subtract, c.add, c['last-move']];
  const index = moves.filter((start) => frame >= start + 22).length;
  const moving = moves.find((start) => frame >= start && frame < start + 22);
  const opacity = moving === undefined ? enter(frame, c.start)
    : interpolate(frame, [moving, moving + 5], [1, .18], ease);
  const [x, y] = [['3', '1'], ['2', '1'], ['2', '3'], ['−1', '3']][index];
  return <div className="tsr-readout" style={{opacity}}>
    <i /><span>(</span><b className="tsr-row">{x}</b>, <b className="tsr-column">{y}</b><span>)</span>
  </div>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue])!;
  const entrance = shot.id === 'hook' ? 1 : enter(frame, c[shot.cue]);
  const end = shot.id === 'every';
  return <AbsoluteFill className="three-slide">
    <div className="tsr-brand"><span className="tsr-mark"><i/><i/><i/></span>NOVA</div>
    <h1 className={'tsr-head ' + (end ? 'tsr-head-final' : '')} style={{
      opacity: .35 + .65 * entrance, transform: 'translateY(' + (15 * (1 - entrance)) + 'px)',
    }}>
      {shot.title.split('\n').map((line, index) => <span key={line}
        className={index === 1 ? 'tsr-emphasis' : ''}>{line}</span>)}
    </h1>
    <Diagram timeline={timeline} shot={shot}/>
    <PixelReadout timeline={timeline} frame={frame}/>
    <ProofNote timeline={timeline} frame={frame} shot={shot.id}/>
    <Captions timeline={timeline} className="tsr-caption"/>
  </AbsoluteFill>;
}
