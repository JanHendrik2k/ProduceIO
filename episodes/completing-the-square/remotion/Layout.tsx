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
type Beat = {start: number; content: ReactNode};

function progress(frame: number, start: number, duration = 14) {
  return interpolate(frame, [start, start + duration], [0, 1], ease);
}

function mix(from: number, to: number, fraction: number) {
  return from + (to - from) * fraction;
}

function TimedText({frame, beats}: {frame: number; beats: Beat[]}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const current = beats[index];
  const previous = beats[index - 1];
  const outgoing = previous ? progress(frame, current.start, 7) : 1;
  const incoming = previous ? progress(frame, current.start + 7, 7) : 1;
  return <>
    {previous?.content && outgoing < 1 && <div className="square-text-layer"
      style={{opacity: 1 - outgoing, transform: `translateY(${-9 * outgoing}px)`}}>
      {previous.content}
    </div>}
    {current.content && <div className="square-text-layer"
      style={{opacity: incoming, transform: `translateY(${9 * (1 - incoming)}px)`}}>
      {current.content}
    </div>}
  </>;
}

function ProofReadout({frame, cues}: {frame: number; cues: Cues}) {
  const beats = [
    {
      start: 0,
      content: <span className="square-area-total"><small>Total area</small>39</span>,
    },
    {
      start: cues['strip-area'],
      content: <><span className="square-mint">x²</span> + <span className="square-blue">10x</span> = 39</>,
    },
    {
      start: cues['twenty-five'],
      content: <>39 + <span className="square-gold">25</span></>,
    },
    {
      start: cues['area-64'],
      content: <>39 + <span className="square-gold">25</span> = 64</>,
    },
    {
      start: cues['side-8'],
      content: <>x + 5 = <span className="square-blue">8</span></>,
    },
    {
      start: cues['subtract-5'],
      content: <>x = <span className="square-blue">8</span> − 5</>,
    },
    {
      start: cues['side-3'],
      content: <>x = 8 − 5 = <span className="square-mint">3</span></>,
    },
  ];
  const moved = progress(frame, cues.turn, 35);
  return <div className="square-readout" style={{top: mix(1108, 1310, moved)}}>
    <TimedText frame={frame} beats={beats}/>
  </div>;
}

function RealSolutions({frame, cues}: {frame: number; cues: Cues}) {
  const branches = progress(frame, cues['negative-8'], 16);
  const squareOfNegative = progress(frame, cues['negative-square']);
  const roots = progress(frame, cues['negative-13'], 16);
  const length = progress(frame, cues['only-length']);

  return <div className="square-algebra">
    <div className="square-balance">
      <span className="square-mint">x²</span> + <span className="square-blue">10x</span> +{' '}
      <span className="square-gold">25</span> = 39 + <span className="square-gold">25</span>
    </div>
    <div className="square-completed-equation">(x + 5)² = 64</div>
    <div className="square-branches"
      style={{height: 116 * branches + 115 * Math.max(roots, squareOfNegative) + 44 * length, opacity: branches}}>
      <div className="square-branch">
        <div>x + 5 = <span className="square-mint">8</span></div>
        <div className="square-root square-mint" style={{opacity: roots}}>x = 3</div>
        <div className="square-length-label square-mint" style={{opacity: length}}>Square’s side</div>
      </div>
      <div className="square-branch">
        <div>x + 5 = <span className="square-rose">−8</span></div>
        <div className="square-root-detail" style={{opacity: squareOfNegative * (1 - roots)}}>(−8)² = 64</div>
        <div className="square-root square-rose" style={{opacity: roots * (1 - .21 * length)}}>x = −13</div>
      </div>
    </div>
  </div>;
}

function direction(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const dx = (target.x - eye.x) * 1.65;
  const dy = target.y - eye.y;
  const distance = Math.max(1, Math.hypot(dx, dy));
  return {x: dx / distance, y: dy / distance};
}

function gazeAt(frame: number, cues: Cues, eye: Point, close: number) {
  const beats = [
    {start: 0, target: {x: 246, y: 940}},
    {start: cues.unknown, target: {x: 246, y: 868}},
    {start: cues['square-area'], target: {x: 246, y: 940}},
    {start: cues['strip-width'], target: {x: 618, y: 940}},
    {start: cues['strip-area'], target: {x: 540, y: 1155}},
    {start: cues.predict, target: null},
    {start: cues.split, target: {x: 635, y: 940}},
    {start: cues.turn, target: {x: 812, y: 1115}},
    {start: cues.turn + 20, target: {x: 365, y: 1045}},
    {start: cues['outer-edges'], target: {x: 540, y: 607}},
    {start: cues.hole, target: {x: 645, y: 1045}},
    {start: cues['area-39'], target: {x: 420, y: 1355}},
    {start: cues['area-64'], target: {x: 654, y: 1355}},
    {start: cues['side-8'], target: {x: 540, y: 607}},
    {start: cues['subtract-5'], target: {x: 650, y: 765}},
    {start: cues['side-3'], target: {x: 365, y: 765}},
    {start: cues['second-root'], target: {x: 540, y: 930}},
    {start: cues['negative-8'], target: {x: 740, y: 974}},
    {start: cues['negative-13'], target: {x: 740, y: 1075}},
    {start: cues['only-length'], target: {x: 340, y: 1075}},
    {start: cues.recap, target: {x: 645, y: 1045}},
    {start: close, target: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const current = beats[index];
  const previous = beats[index - 1] ?? current;
  const from = direction(previous.target, eye);
  const to = direction(current.target, eye);
  const turn = progress(frame, current.start, 12);
  return {x: mix(from.x, to.x, turn), y: mix(from.y, to.y, turn)};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const {cues, fps} = timeline;
  const outro = cues['follow-outro'];
  const close = outro - Math.round(.9 * fps);
  const closeProgress = progress(frame, close, Math.round(.6 * fps));
  const formulas = progress(frame, cues['second-root'], 16) * (1 - progress(frame, cues.recap, 16));
  const proof = (1 - formulas) * (1 - closeProgress);
  const actor = {x: 540, top: mix(360, 684, closeProgress), width: mix(210, 470, closeProgress)};
  const eye = {x: actor.x - .04 * actor.width, y: actor.top + .28 * actor.width};
  const gaze = gazeAt(frame, cues, eye, close);
  const curious = frame < cues.unknown || (frame >= cues.predict && frame < cues.split) ||
    (frame >= cues.hole && frame < cues['add-tile']);
  const happy = (frame >= cues['side-3'] && frame < cues['second-root']) || frame >= cues['only-length'];
  const mood = happy ? 'happy' : curious ? 'curious' : 'idle';
  const emphasis = Math.max(...[cues['add-tile'], cues['side-3'], cues['negative-13'], outro].map(
    (start) => Math.sin(Math.PI * progress(frame, start, 22)),
  ));
  const blinkPhase = (frame / fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (cues['follow-mid'] + 7)) / 4);
  const headings = [
    {start: 0, content: <>How wide is the<br/><span className="square-mint">mint square?</span></>},
    {start: cues.split, content: <>Make a square</>},
    {start: cues['second-root'], content: <>Two answers?</>},
    {start: cues.recap, content: <>Completing the square</>},
  ];

  return <AbsoluteFill className="completing-square">
    <div className="square-brand">ScienceVisualized</div>
    <div className="square-heading" style={{opacity: 1 - closeProgress}}>
      <TimedText frame={frame} beats={headings}/>
    </div>
    {proof > 0 && <div className="square-proof" style={{opacity: proof}}>
      <div className="square-diagram"><Diagram/></div>
      <ProofReadout frame={frame} cues={cues}/>
    </div>}
    {formulas > 0 && <div className="square-algebra-layer" style={{opacity: formulas}}>
      <RealSolutions frame={frame} cues={cues}/>
    </div>}
    <div className="square-sigma" style={{left: actor.x, top: actor.top, width: actor.width}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-mid']} left={622} centerY={475}/>
    <SigmaFollow variant="pop" cueFrame={outro} left={691} centerY={948}/>
    <Captions timeline={timeline} className="square-captions"/>
  </AbsoluteFill>;
}
