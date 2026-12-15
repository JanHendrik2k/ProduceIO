import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const ease = (x: number) => (1 - Math.cos(Math.PI * x)) / 2;
const progress = (frame: number, start: number, end: number) => interpolate(
  frame, [start, Math.max(start + 1, end)], [0, 1],
  {easing: ease, extrapolateLeft: 'clamp', extrapolateRight: 'clamp'},
);
const fade = (frame: number, cue: number, span = 14) => progress(frame, cue, cue + span);
const pulse = (frame: number, cue: number) => Math.sin(Math.PI * fade(frame, cue, 20));

type Cues = Timeline['cues'];
type Point = {x: number; y: number};

const headings: Record<string, [string, string, string?]> = {
  predict: ['One lap.', 'How many spins?'],
  count: ['Follow the', 'gold arrow.', 'gold'],
  reference: ['Where’s the', 'extra turn?'],
  rims: ['Match the', 'two rims.'],
  add: ['The turns', 'add up.'],
  close: ['Two spins.', 'One lap.', 'mint'],
};

function Heading({timeline, frame}: LayoutProps & {frame: number}) {
  const index = timeline.shots.findLastIndex(({cue}) => frame >= timeline.cues[cue]);
  const active = timeline.shots[index];
  const amount = index === 0 ? 1 : fade(frame, timeline.cues[active.cue], 14);
  const previous = timeline.shots[index - 1];
  const title = (id: string, opacity: number, offset: number) => {
    const [first, second, color] = headings[id];
    return <div className="coin-heading" style={{opacity, transform: 'translateY(' + offset + 'px)'}}>
      <div>{first}</div>
      <div className={color ? 'coin-color-' + color : undefined}>{second}</div>
    </div>;
  };
  return <>
    {previous && amount < 1 && title(previous.id, 1 - amount, -12 * amount)}
    {title(active.id, amount, 12 * (1 - amount))}
  </>;
}

function angles(frame: number, c: Cues) {
  // The coin centers follow the same cue windows and sine ramp as the Manim scene.
  if (frame >= c.add) {
    return 2 * Math.PI * progress(frame, c.add, Math.min(c.add + 156, c.result - 12));
  }
  if (frame >= c.compare) {
    return 2 * Math.PI * progress(frame, c.rims, c['rim-full']);
  }
  if (frame >= c['reference-roll']) {
    return 2 * Math.PI * progress(frame, c['reference-roll'], c.compare - 12);
  }
  if (frame >= c.second) {
    return Math.PI * (1 + progress(frame, c.second, Math.min(c.second + 60, c.two - 10)));
  }
  return Math.PI * progress(frame, c['move-first'], c.half);
}

function narratorGaze(frame: number, c: Cues, actor: Point) {
  const angle = angles(frame, c);
  const centerX = 422 + 118 * fade(frame, c.roll, 20) * (1 - fade(frame, c.result, 18));
  const coin = {x: centerX + 236 * Math.cos(angle), y: 923 - 236 * Math.sin(angle)};
  const fixed = {x: centerX, y: 923};
  const introduction = 1 - fade(frame, c.question, 13);
  const reveal = fade(frame, c.roll, 13) * (1 - fade(frame, c.why, 13));
  const reference = fade(frame, c.reference, 13) * (1 - fade(frame, c.result, 16));
  const viewerMix = Math.max(introduction, reveal, reference);
  const contactMix = fade(frame, c.reference, 13) * (1 - fade(frame, c['reference-roll'], 13));
  const target: Point = {
    x: coin.x + (fixed.x - coin.x) * .5 * contactMix,
    y: coin.y + (fixed.y - coin.y) * .5 * contactMix,
  };
  const dx = (target.x - (actor.x - 9)) * 1.9;
  const dy = target.y - (actor.y + 62);
  const distance = Math.hypot(dx, dy);
  return {x: viewerMix * dx / distance, y: viewerMix * dy / distance};
}

function Count({laps, spins, opacity}: {laps: string; spins: string; opacity: number}) {
  return <div className="coin-readout coin-count" style={{opacity}}>
    <div>
      <div className="coin-number">{laps}</div>
      <div className="coin-unit">Lap around</div>
    </div>
    <div className="coin-count-divider"/>
    <div>
      <div className="coin-number coin-color-gold">{spins}</div>
      <div className="coin-unit">{spins === '1' ? 'Full spin' : 'Full spins'}</div>
    </div>
  </div>;
}

function Total({frame, cues: c}: {frame: number; cues: Cues}) {
  const blue = fade(frame, c['first-term'], 13);
  const gold = fade(frame, c['second-term'], 13);
  const total = fade(frame, c.result, 16);
  const left = 540 + 130 * (2 - gold - total);
  return <div className="coin-readout coin-total" style={{left}}>
    <div className="coin-term" style={{opacity: blue}}>
      <div className="coin-number coin-color-blue">1</div>
      <div className="coin-unit">Blue turn</div>
    </div>
    <div className="coin-operator" style={{opacity: gold}}>+</div>
    <div className="coin-term" style={{opacity: gold}}>
      <div className="coin-number coin-color-gold">1</div>
      <div className="coin-unit">Extra turn</div>
    </div>
    <div className="coin-operator" style={{opacity: total}}>=</div>
    <div className="coin-term" style={{opacity: total}}>
      <div className="coin-number coin-color-mint">2</div>
      <div className="coin-unit">Spins per lap</div>
    </div>
  </div>;
}

function Readout({frame, cues: c}: {frame: number; cues: Cues}) {
  if (frame >= c['first-term']) return <Total frame={frame} cues={c}/>;
  if (frame >= c.relative && frame < c.add) {
    const opacity = fade(frame, c.relative, 12) * (1 - fade(frame, c.add - 10, 10));
    return <div className="coin-readout coin-notes" style={{opacity}}>
      <span className="coin-color-gold">1 extra turn</span>
      <span> relative to blue</span>
    </div>;
  }
  if (frame >= c.compare && frame < c.relative) {
    const opacity = fade(frame, c.compare, 14) * (1 - fade(frame, c.relative - 8, 8));
    return <div className="coin-readout coin-legend" style={{opacity}}>
      <span className="coin-color-blue">Fixed rim</span>
      <span className="coin-rim-equals" style={{opacity: fade(frame, c['rim-full'], 12)}}>=</span>
      <span className="coin-color-gold">Rolling rim</span>
    </div>;
  }
  if (frame >= c.reference && frame < c.compare) {
    return <div className="coin-readout coin-notes" style={{
      opacity: fade(frame, c.reference, 14) * (1 - fade(frame, c.compare - 10, 10)),
    }}>
      <span className="coin-color-blue">Blue</span>
      <span> always points inward</span>
    </div>;
  }
  if (frame >= c.two && frame < c.why) {
    return <Count laps="1" spins="2" opacity={fade(frame, c.two) * (1 - fade(frame, c.why - 8, 8))}/>;
  }
  if (frame >= c.half && frame < c.second + 8) {
    return <Count laps="½" spins="1" opacity={fade(frame, c.half) * (1 - fade(frame, c.second, 8))}/>;
  }
  return null;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const side = fade(frame, c.roll, 20) * (1 - fade(frame, c.result, 18));
  const actor = {x: 540 - 270 * side, y: 483 - 67 * side};
  const gaze = narratorGaze(frame, c, actor);
  const mood = frame >= c.result || (frame >= c.half && frame < c.why) ? 'happy'
    : frame < c.roll || (frame >= c.why && frame < c.reference) ? 'curious' : 'idle';
  const emphasis = Math.max(pulse(frame, c.half), pulse(frame, c.two), pulse(frame, c.result));
  const naturalBlink = 1 - Math.abs((frame / timeline.fps + .8) % 3.9 - 3.7) / .105;
  const blink = Math.max(0, naturalBlink, 1 - Math.abs(frame - (c.roll - 11)) / 4);

  return <AbsoluteFill className="coin-episode">
    <div className="coin-brand">ScienceVisualized</div>
    <Heading timeline={timeline} frame={frame}/>
    <Diagram/>
    <div className="coin-narrator" style={{left: actor.x - 111, top: actor.y}}>
      <SigmaNarrator timeline={timeline} gaze={gaze} mood={mood} blink={blink} emphasis={emphasis}/>
    </div>
    {frame < c.roll && <div className="coin-opening-labels" style={{
      opacity: 1 - fade(frame, c.roll - 10, 10),
    }}>
      <span>Fixed</span>
      <span className="coin-color-gold">Rolling</span>
    </div>}
    <Readout frame={frame} cues={c}/>
    <Captions timeline={timeline} className="coin-captions"/>
  </AbsoluteFill>;
}
