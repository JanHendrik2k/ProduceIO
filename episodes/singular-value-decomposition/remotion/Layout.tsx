import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const smooth = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const fade = (frame: number, start: number, frames = 16) =>
  interpolate(frame, [start, start + frames], [0, 1], smooth);

const mix = (start: number, end: number, amount: number) => start + (end - start) * amount;

type Point = {x: number; y: number};
type Cues = Timeline['cues'];

function lookAt(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = (target.x - eye.x) * 1.6;
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, c: Cues, eye: Point) {
  const beats = [
    {start: 0, target: null},
    {start: 12, target: {x: 540, y: 840}},
    {start: c.push, target: {x: 674, y: 778}},
    {start: c.ellipse, target: {x: 642, y: 830}},
    {start: c.question, target: null},
    {start: c.longest, target: {x: 708, y: 759}},
    {start: c['input-tangent'], target: {x: 315, y: 810}},
    {start: c['circle-tangent'], target: {x: 386, y: 763}},
    {start: c['mapped-tangent'], target: {x: 715, y: 805}},
    {start: c['farthest-tangent'], target: {x: 827, y: 752}},
    {start: c['two-axes'], target: {x: 577, y: 860}},
    {start: c['line-up'], target: {x: 493, y: 845}},
    {start: c.stretch, target: {x: 653, y: 875}},
    {start: c['turn-back'], target: {x: 642, y: 786}},
    {start: c.name, target: null},
    {start: c.formula, target: {x: 700, y: 1315}},
    {start: c.zero, target: {x: 541, y: 866}},
    {start: c['outro-setup'], target: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const from = lookAt(beats[index - 1]?.target ?? null, eye);
  const to = lookAt(beat.target, eye);
  const amount = fade(frame, beat.start, 13);
  return {x: mix(from.x, to.x, amount), y: mix(from.y, to.y, amount)};
}

function Factors({frame, cues: c}: {frame: number; cues: Cues}) {
  const start = fade(frame, c['line-up']);
  const formula = fade(frame, c.formula);
  const zeroScale = fade(frame, c.zero + 7, 13);
  const steps = [
    {cue: c['line-up'], label: 'Line up'},
    {cue: c.stretch, label: 'Scale'},
    {cue: c['turn-back'], label: 'Final turn'},
  ];
  const selected = steps.findLastIndex(({cue}) => frame >= cue);
  return <>
    {start > 0 && formula < 1 && <div className="svd-factor-steps" style={{opacity: start * (1 - formula)}}>
      {steps.map(({cue, label}, index) => <span key={cue}>
        {index > 0 && <span className="svd-step-arrow" aria-hidden>→</span>}
        <span className={index === selected ? 'svd-factor-current' : undefined}>{label}</span>
      </span>)}
    </div>}
    {formula > 0 && <div className="svd-formula" style={{opacity: formula}} aria-label="A equals U Sigma V transpose">
      <div className="svd-formula-factor"><span>A =</span></div>
      <div className="svd-formula-factor"><span>U</span><small>Final turn</small></div>
      <div className="svd-formula-factor svd-mint"><span>Σ</span><small>Scale</small></div>
      <div className="svd-formula-factor"><span>V<sup>T</sup></span><small>Line up</small></div>
    </div>}
    {zeroScale > 0 && <div className="svd-zero-scale" style={{opacity: zeroScale}}>0× on one axis</div>}
  </>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const introTitle = 1 - fade(frame, c.longest, 21);
  const nameTitle = fade(frame, c.name, 21);
  const outro = fade(frame, c['outro-setup'], 23);
  const titlePresent = Math.max(introTitle, nameTitle);
  const actorWidth = mix(mix(265, 220, titlePresent), 490, outro);
  const actorTop = mix(mix(233, 341, titlePresent), 600, outro);
  const gaze = gazeAt(frame, c, {x: 540 - actorWidth * .04, y: actorTop + actorWidth * .28});
  const emphasis = Math.max(...[c.longest, c['two-axes'], c.stretch, c.name, c['follow-outro']].map((cue) =>
    Math.sin(Math.PI * fade(frame, cue, 22)),
  ));
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (c['follow-pause'] + 13)) / 4);
  const mood = frame >= c['two-axes'] ? 'happy'
    : frame >= c.question && frame < c.longest ? 'curious' : 'idle';
  const diagramLabels = fade(frame, c['input-tangent']) * (1 - fade(frame, c['line-up']));

  return <AbsoluteFill className="svd-episode">
    <div className="svd-brand">ScienceVisualized</div>
    <div style={{opacity: 1 - outro}}>
      {introTitle > 0 && <h1 className="svd-title" style={{opacity: introTitle}}>
        How a matrix<br/>hides two stretches
      </h1>}
      {nameTitle > 0 && <h1 className="svd-title" style={{opacity: nameTitle}}>
        Singular value<br/><span className="svd-mint">decomposition</span>
      </h1>}
      {outro < 1 && <Diagram/>}
      {diagramLabels > 0 && <div className="svd-diagram-labels" style={{opacity: diagramLabels}}>
        <span>Input circle</span><span>Output ellipse</span>
      </div>}
      <Factors frame={frame} cues={c}/>
    </div>
    <div className="svd-sigma" style={{width: actorWidth, top: actorTop}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={c['follow-pause']} left={637} centerY={466}/>
    <SigmaFollow variant="pop" cueFrame={c['follow-outro']} left={703} centerY={866}/>
    <Captions timeline={timeline} className="svd-captions"/>
  </AbsoluteFill>;
}
