import type {ReactNode} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import SigmaFollow from '../../../remotion/src/SigmaFollow';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

type Point = {x: number; y: number};
type Beat<T> = {start: number; content: T};
type Cues = Timeline['cues'];

const ease = {
  easing: Easing.inOut(Easing.cubic),
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

const fade = (frame: number, start: number, duration = 14) =>
  interpolate(frame, [start, start + duration], [0, 1], ease);

const mix = (from: number, to: number, progress: number) => from + (to - from) * progress;

function Transition({frame, beats, className}: {
  frame: number;
  beats: Beat<ReactNode>[];
  className: string;
}) {
  const active = beats.findLastIndex(({start}) => frame >= start);
  const blend = active === 0 ? 1 : fade(frame, beats[active].start);
  return <>
    {active > 0 && blend < 1 && <div className={className} style={{
      opacity: 1 - blend, transform: `translateY(${-12 * blend}px)`,
    }}>{beats[active - 1].content}</div>}
    <div className={className} style={{
      opacity: blend, transform: `translateY(${12 * (1 - blend)}px)`,
    }}>{beats[active].content}</div>
  </>;
}

function Heading({frame, cues}: {frame: number; cues: Cues}) {
  return <Transition frame={frame} className="party-heading" beats={[
    {start: 0, content: <>Can six guests<br/>avoid <span className="party-mint">this trio?</span></>},
    {start: cues.legend, content: <>Who knows<br/>whom?</>},
    {start: cues.pick, content: <>Pick one guest</>},
    {start: cues['case-one'], content: <>If two have met</>},
    {start: cues['case-two'], content: <>If none have met</>},
    {start: cues.swap, content: <>Swap the colors</>},
    {start: cues['five-guests'], content: <>What about five?</>},
    {start: cues.verdict, content: <>Six is the minimum</>},
  ]}/>;
}

function Key({gold = false, children}: {gold?: boolean; children: ReactNode}) {
  return <span className={`party-key ${gold ? 'party-gold' : 'party-mint'}`}>
    <span className={gold ? 'party-dash' : 'party-solid'}/>{children}
  </span>;
}

function Readout({frame, cues}: {frame: number; cues: Cues}) {
  const legend = <div className="party-key-row">
    <Key>Have met</Key>
    <Key gold>Never met</Key>
  </div>;
  return <Transition frame={frame} className="party-readout" beats={[
    {start: 0, content: <div className="party-hook-key">
      <span>3 mutual acquaintances</span>
      <span>or 3 mutual strangers</span>
    </div>},
    {start: cues.legend, content: null},
    {start: cues['mint-key'], content: <Key>Have met</Key>},
    {start: cues['gold-key'], content: legend},
    {start: cues['five-links'], content: <>5 connections</>},
    {start: cues['three-links'], content: <>At least 3 of one kind</>},
    {start: cues.mint, content: <Key>Keep 3 mint lines</Key>},
    {start: cues['case-one'], content: null},
    {start: cues['close-mint'], content: <span className="party-mint">3 mutual acquaintances</span>},
    {start: cues['case-two'], content: null},
    {start: cues['close-gold'], content: <span className="party-gold">3 mutual strangers</span>},
    {start: cues.swap, content: legend},
    {start: cues['five-guests'], content: null},
    {start: cues.pentagon, content: <Key>Pentagon</Key>},
    {start: cues.star, content: <div className="party-key-row"><Key>Pentagon</Key><Key gold>Star</Key></div>},
    {start: cues['no-triangle'], content: <div className="party-key-paired">
      <Key>Pentagon</Key><Key gold>Star</Key>
    </div>},
    {start: cues.verdict, content: <div className="party-verdict">
      <span>5 can avoid it</span>
      <span className="party-mint">6 guarantee it</span>
    </div>},
  ]}/>;
}

function direction(eye: Point, target: Point | null) {
  if (target === null) return {x: 0, y: 0};
  const dx = (target.x - eye.x) * 1.55;
  const dy = (target.y - eye.y) * .69;
  const magnitude = Math.max(1, Math.hypot(dx, dy));
  return {x: dx / magnitude, y: dy / magnitude};
}

function gaze(frame: number, cues: Cues, eye: Point, outroStart: number) {
  const beats: Beat<Point | null>[] = [
    {start: 0, content: null},
    {start: 13, content: {x: 450, y: 735}},
    {start: cues.pairs, content: {x: 696, y: 950}},
    {start: cues.predict, content: null},
    {start: cues['mint-key'], content: {x: 360, y: 880}},
    {start: cues['gold-key'], content: {x: 710, y: 958}},
    {start: cues.pick, content: {x: 540, y: 685}},
    {start: cues['five-links'], content: {x: 715, y: 964}},
    {start: cues['three-links'], content: {x: 405, y: 924}},
    {start: cues.endpoints, content: {x: 635, y: 1000}},
    {start: cues['case-one'], content: {x: 420, y: 1018}},
    {start: cues['close-mint'], content: {x: 454, y: 865}},
    {start: cues['case-two'], content: {x: 752, y: 1055}},
    {start: cues['close-gold'], content: {x: 643, y: 1137}},
    {start: cues.swap, content: {x: 531, y: 951}},
    {start: cues['five-guests'], content: null},
    {start: cues.neighbors, content: {x: 646, y: 822}},
    {start: cues.pentagon, content: {x: 348, y: 948}},
    {start: cues.star, content: {x: 730, y: 938}},
    {start: cues.verdict, content: null},
    {start: outroStart, content: null},
  ];
  const index = beats.findLastIndex(({start}) => frame >= start);
  const previous = direction(eye, beats[index - 1]?.content ?? null);
  const next = direction(eye, beats[index].content);
  const amount = fade(frame, beats[index].start, 12);
  return {x: mix(previous.x, next.x, amount), y: mix(previous.y, next.y, amount)};
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const cues = timeline.cues;
  const outroCue = cues['follow-outro'];
  const outroStart = outroCue - 23;
  const outro = fade(frame, outroStart, 23);
  const cornerNote = fade(frame, cues['no-triangle'], 18) * (1 - fade(frame, cues.verdict, 12));
  const actorWidth = mix(228, 470, outro);
  const actorTop = mix(352, 649, outro);
  const actorEye = {x: 540 - .044 * actorWidth, y: actorTop + .28 * actorWidth};
  const mood = frame >= cues.verdict || (frame >= cues['close-mint'] && frame < cues['case-two'])
    || (frame >= cues['close-gold'] && frame < cues.swap) ? 'happy'
    : frame < cues.legend || (frame >= cues['case-two'] && frame < cues['close-gold'])
    || (frame >= cues['five-guests'] && frame < cues.neighbors) ? 'curious' : 'idle';
  const emphasis = Math.max(...[cues['close-mint'], cues['close-gold'], cues.verdict, outroCue].map((cue) =>
    Math.sin(Math.PI * fade(frame, cue, 21)),
  ));
  const blinkPhase = (frame / timeline.fps + .8) % 3.9;
  const blink = Math.max(0, 1 - Math.abs(blinkPhase - 3.7) / .105,
    1 - Math.abs(frame - (cues['follow-mid'] + 10)) / 4);

  return <AbsoluteFill className="party-episode">
    <div className="party-brand">ScienceVisualized</div>
    {outro < 1 && <AbsoluteFill style={{opacity: 1 - outro}}>
      <Diagram/>
      <Heading frame={frame} cues={cues}/>
      {cornerNote > 0 && <div className="party-corner-note" style={{opacity: cornerNote}}>
        Only guest dots count as corners
      </div>}
      <Readout frame={frame} cues={cues}/>
    </AbsoluteFill>}
    <div className="party-sigma" style={{top: actorTop, width: actorWidth}}>
      <SigmaNarrator timeline={timeline} gaze={gaze(frame, cues, actorEye, outroStart)}
        mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    <SigmaFollow variant="pop" cueFrame={cues['follow-mid']} left={625} centerY={484}/>
    <SigmaFollow variant="pop" cueFrame={outroCue} left={697} centerY={916}/>
    <Captions timeline={timeline} className="party-captions"/>
  </AbsoluteFill>;
}
