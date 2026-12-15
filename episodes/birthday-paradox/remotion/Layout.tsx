import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import type {ReactNode} from 'react';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const ease = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};

function progress(frame: number, start: number, duration = 16) {
  return interpolate(frame, [start, start + duration], [0, 1], ease);
}

function CueText({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  if (index < 0) return null;

  const active = beats[index];
  const previous = beats[index - 1];
  const amount = active.start === 0 ? 1 : progress(frame, active.start);
  return <>
    {previous?.content && amount < 1 && <div key={previous.start} className={className} style={{
      opacity: 1 - amount, transform: `translateY(${-10 * amount}px)`,
    }}>{previous.content}</div>}
    {active.content && <div key={active.start} className={className} style={{
      opacity: amount, transform: `translateY(${10 * (1 - amount)}px)`,
    }}>{active.content}</div>}
  </>;
}

function Fraction({numerator}: {numerator: number}) {
  return <span className="birthday-fraction">
    <span className="birthday-mint">{numerator}</span>
    <span>365</span>
  </span>;
}

function Chances({person}: {person: number}) {
  const used = person - 1;
  return <div className="birthday-step">
    <div className="birthday-step-label">
      <strong>Person {person}</strong>
      <span className={used ? 'birthday-gold' : ''}>{used} {used === 1 ? 'date' : 'dates'} taken</span>
    </div>
    <Fraction numerator={365 - used}/>
    <div className="birthday-step-explainer">Chance of a<br/>free date</div>
  </div>;
}

function Product() {
  return <div className="birthday-product" aria-label="365 over 365 times 364 over 365 times 363 over 365 times more factors through 343 over 365">
    <Fraction numerator={365}/><span>×</span>
    <Fraction numerator={364}/><span>×</span>
    <Fraction numerator={363}/><span>×</span>
    <span>⋯</span><span>×</span>
    <Fraction numerator={343}/>
  </div>;
}

function gazeDirection(target: Point | null, eye: Point): Point {
  if (!target) return {x: 0, y: 0};
  const x = 2.1 * (target.x - eye.x);
  const y = target.y - eye.y;
  const length = Math.max(1, Math.hypot(x, y));
  return {x: x / length, y: y / length};
}

function gazeAt(frame: number, eye: Point, beats: Beat<Point | null>[]) {
  const index = beats.findLastIndex(({start}) => frame >= start);
  const beat = beats[index];
  const from = gazeDirection(beats[index - 1]?.content ?? null, eye);
  const to = gazeDirection(beat.content, eye);
  const amount = progress(frame, beat.start, 14);
  return {x: from.x + (to.x - from.x) * amount, y: from.y + (to.y - from.y) * amount};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const {cues, fps} = timeline;
  const outro = cues['follow-outro'];
  const settle = progress(frame, outro - 18, 27);
  const proofOpacity = 1 - progress(frame, outro - 22, 18);
  const actorX = 540;
  const actorTop = 385 + 309 * settle;
  const actorWidth = 186 + 196 * settle;
  const eye = {x: actorX, y: actorTop + actorWidth * 45 / 160};
  const boardY = 582 - 33 * progress(frame, cues['one-person'], 23);
  const barY = boardY + 345;

  const gaze = gazeAt(frame, eye, [
    {start: 0, content: null},
    {start: cues.question, content: {x: 660, y: 910}},
    {start: cues['any-two'], content: {x: 490, y: 750}},
    {start: cues['think-day'], content: {x: 550, y: 270}},
    {start: cues.predict, content: null},
    {start: cues.reveal, content: {x: 602, y: 287}},
    {start: cues['one-person'], content: {x: 490, y: 675}},
    {start: cues.pairs, content: {x: 660, y: 920}},
    {start: cues['pair-count'], content: {x: 540, y: 1291}},
    {start: cues.calendar, content: {x: 425, y: 760}},
    {start: cues.first, content: {x: 340, y: 758}},
    {start: cues.second, content: {x: 301, y: 711}},
    {start: cues.third, content: {x: 335, y: 711}},
    {start: cues.last, content: {x: 441, y: 857}},
    {start: cues.multiply, content: {x: 535, y: 1305}},
    {start: cues['no-match'], content: {x: 364, y: barY}},
    {start: cues.complement, content: {x: 716, y: barY}},
    {start: outro - 18, content: null},
  ]);
  const blinkPhase = (frame / fps + .4) % 3.8;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 2.9) / .12,
    1 - Math.abs(frame - (cues['follow-mid'] - 7)) / 4);
  const emphasis = Math.max(...[cues.reveal, cues['pair-count'], cues.answer, outro].map((cue) =>
    Math.sin(Math.PI * progress(frame, cue, 24))));
  const mood = frame < cues.reveal ? 'curious'
    : frame < cues['one-person'] || frame >= cues.complement ? 'happy' : 'idle';

  const headings = [
    {start: 0, content: <span>23 people.<br/>A shared birthday?</span>},
    {start: cues['think-day'], content: <span>365 dates.<br/>23 people.</span>},
    {start: cues.predict, content: <span>Would you bet<br/>on a match?</span>},
    {start: cues.reveal, content: <span className="birthday-mint">Just over 50%</span>},
    {start: cues['one-person'], content: <span>How many chances<br/>to match?</span>},
    {start: cues.calendar, content: <span>What if they’re<br/>all different?</span>},
    {start: cues.first, content: 'Pick an unused day'},
    {start: cues.multiply, content: 'Multiply the chances'},
    {start: cues['no-match'], content: 'The chance of no match'},
    {start: cues.complement, content: 'A shared birthday'},
  ];
  const readouts = [
    {start: cues['one-person'], content: <strong>22 comparisons</strong>},
    {start: cues.pairs, content: <>Every possible pair</>},
    {start: cues['pair-count'], content: <div className="birthday-pairs">
      <strong className="birthday-mint">253 possible pairs</strong>
      <span>23 × 22 ÷ 2 = 253</span>
    </div>},
    {start: cues.calendar, content: null},
    {start: cues.assume, content: <strong>365 equally likely dates</strong>},
    {start: cues.first, content: <Chances person={1}/>},
    {start: cues.second, content: <Chances person={2}/>},
    {start: cues.third, content: <Chances person={3}/>},
    {start: cues.last, content: <Chances person={23}/>},
    {start: cues.multiply, content: <Product/>},
    {start: cues['no-match'], content: null},
    {start: cues.answer, content: <div className="birthday-complement">
      100% − <span className="birthday-gold">49.3%</span> = <span className="birthday-mint">50.7%</span>
    </div>},
  ];

  const noMatch = progress(frame, cues['no-match'] + 10);
  const match = progress(frame, cues.complement + 10);
  return <AbsoluteFill className="birthday">
    <div className="birthday-brand">ScienceVisualized</div>
    <AbsoluteFill style={{opacity: proofOpacity}}>
      <CueText frame={frame} className="birthday-heading" beats={headings}/>
      <div style={{position: 'absolute', top: boardY}}><Diagram/></div>
      <CueText frame={frame} className="birthday-readout" beats={readouts}/>
      <div className="birthday-percent birthday-gold" style={{left: 364, top: barY + 68, opacity: noMatch}}>
        <strong>49.3%</strong><span>All different</span>
      </div>
      <div className="birthday-percent birthday-mint" style={{left: 716, top: barY + 68, opacity: match}}>
        <strong>50.7%</strong><span>At least one match</span>
      </div>
    </AbsoluteFill>
    <div className="birthday-sigma" style={{left: actorX, top: actorTop, width: actorWidth}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} emphasis={emphasis} blink={blink}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-mid']} left={654} centerY={477}/>
    <SigmaFollow variant="pop" cueFrame={outro} left={748} centerY={864}/>
    <Captions timeline={timeline} className="birthday-captions"/>
  </AbsoluteFill>;
}
