import {AbsoluteFill, Easing, Img, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps, Timeline} from '../../../remotion/src/types';
import Diagram from './Diagram';
import './style.css';

const smooth = {easing: Easing.out(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const easeIn = (frame: number, cue: number, frames = 12) => interpolate(frame, [cue, cue + frames], [0, 1], smooth);

function Ratio({top, bottom}: {top: string; bottom: string}) {
  return <span className="bt-ratio"><span>{top}</span><span>{bottom}</span></span>;
}

function Measure({name, value}: {name: string; value: string}) {
  return <div><span>{name}</span><strong>{value}</strong></div>;
}

function Evidence({timeline, shotId, frame}: {timeline: Timeline; shotId: string; frame: number}) {
  const c = timeline.cues;
  if (shotId === 'hook') return null;
  if (shotId === 'challenge') {
    return <div className="bt-evidence">
      {frame >= c.guess ? <div className="bt-guess" style={{opacity: easeIn(frame, c.guess, 10)}}>What odds would you give it?</div>
        : <div className="bt-legend"><span>The chord</span><span>Triangle side</span></div>}
    </div>;
  }
  if (shotId === 'midpoint') {
    return <div className="bt-evidence bt-rule">
      <span>Closer to center</span><b>→</b><span>Longer chord</span>
    </div>;
  }
  if (shotId === 'geometry') {
    const inside = frame >= c.target;
    const cosine = frame >= c.cosine;
    const bisected = frame >= c.bisect;
    const afterArc = frame >= c.arcs;
    if (!afterArc) return null;
    return <div className="bt-evidence">
      <div className="bt-measure-title">{inside ? 'WINNING MIDPOINTS' : 'DISTANCE TO THE TRIANGLE SIDE'}</div>
      <div className={'bt-formula' + (inside ? ' bt-green' : '')}>
        {inside ? <>d &lt; <Ratio top="R" bottom="2" /></>
          : cosine ? <>d = R cos 60° = <Ratio top="R" bottom="2" /></>
          : bisected ? <>120° ÷ 2 = 60°</>
          : <>360° ÷ 3 = 120°</>}
      </div>
    </div>;
  }
  if (shotId === 'compare' || shotId === 'question') {
    return <div className="bt-comparison" style={{opacity: easeIn(frame, c.compare + 5, 16)}}>
      <Measure name="RIM" value="⅓" /><Measure name="DISTANCE" value="½" /><Measure name="AREA" value="¼" />
      <div className="bt-comparison-note" style={{opacity: easeIn(frame, c.sampling, 12)}}>One winning rule. Three sampling rules.</div>
    </div>;
  }

  const measures: Record<string, {heading: string; reveal: number; result: number; top: string; bottom: string; value: string}> = {
    rim: {heading: 'UNIFORM ON THE RIM', reveal: c['rim-arc'], result: c.third, top: '120°', bottom: '360°', value: '⅓'},
    radius: {heading: 'UNIFORM ALONG THE RADIUS', reveal: c['good-half'], result: c.half, top: 'R/2', bottom: 'R', value: '½'},
    disk: {heading: 'UNIFORM OVER THE DISK', reveal: c.area, result: c.quarter, top: 'π(R/2)²', bottom: 'πR²', value: '¼'},
  };
  const measure = measures[shotId];
  const shown = easeIn(frame, measure.reveal);
  const payoff = easeIn(frame, measure.result);
  return <div className="bt-evidence">
    <div className="bt-measure-title">{measure.heading}</div>
    <div className="bt-formula" style={{opacity: shown, transform: 'translateY(' + (16 * (1 - shown)) + 'px)'}}>
      <Ratio top={measure.top} bottom={measure.bottom} />
      <span className="bt-payoff" style={{opacity: payoff, transform: 'translateX(' + (26 * (1 - payoff)) + 'px)'}}>
        <span>=</span> {measure.value}
      </span>
    </div>
  </div>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast(({cue}) => frame >= c[cue])!;
  const titleIn = shot.id === 'hook' ? 1 : easeIn(frame, c[shot.cue], 12);
  const reaction = easeIn(frame, c.guess, 11);
  return <AbsoluteFill className="bertrand">
    <div className="bt-brand"><b>NOVA</b><span />BERTRAND’S PARADOX</div>
    <div className="bt-heading" style={{
      opacity: .46 + .54 * titleIn, transform: 'translateY(' + (23 * (1 - titleIn)) + 'px)',
    }}>
      {shot.title.split('\n').map((line, index) => <div key={line}
        className={shot.id === 'question' && index === 1 ? 'bt-green' : ''}>{line}</div>)}
    </div>
    <Diagram timeline={timeline} shot={shot} />
    <Evidence timeline={timeline} shotId={shot.id} frame={frame} />
    {frame >= c.guess && frame < c.shortcut && <div className="bt-reaction" style={{
      opacity: reaction, transform: 'translateX(' + (42 * (1 - reaction)) + 'px)',
    }}><Img src={staticFile('character/curious.png')} /></div>}
    <Captions timeline={timeline} className="bt-caption" />
  </AbsoluteFill>;
}
