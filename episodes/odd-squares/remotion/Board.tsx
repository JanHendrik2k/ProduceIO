import {OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import type {BoardProps, Timeline} from '../../../remotion/src/types';
import './board.css';

const colors = ['#c5a9ff', '#ffd277', '#8ce6cf', '#ffa58d'];
const layers = ['one', 'three', 'five', 'seven'] as const;
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

const Hook = ({answer}: {answer: number}) => {
  const frame = useCurrentFrame();
  const reveal = interpolate(frame - answer, [0, 12], [0, 1], clamp);
  return <div className="hook">
    <div className="sum">
      {[1, 3, 5, 7].map((number, index) => <div className="term" key={number}>
        {index > 0 && <span className="plus">+</span>}
        <span className="number-tile" style={{color: colors[index]}}>{number}</span>
      </div>)}
    </div>
    <div className="answer" style={{color: reveal > 0 ? '#f5efff' : '#9385af'}}>
      <span>=</span>
      <span style={{transform: `scale(${1 + Math.sin(reveal * Math.PI) * .09})`}}>{reveal > 0 ? '16' : '?'}</span>
    </div>
  </div>;
};

const Proof = ({timeline}: {timeline: Timeline}) => {
  const frame = useCurrentFrame();
  const {cues, cueFrames} = timeline;
  const activeLayer = layers.filter((key) => frame >= cues[key]).length;
  const counting = frame >= cues.row && frame < cues.restore;
  const formula = frame >= cues.formula;
  const pulse = interpolate(frame, [cues.one, cues.seven + cueFrames], [.97, 1.035], clamp);
  const formulaIn = interpolate(frame - cues.formula, [0, cueFrames], [0, 1], clamp);
  const alpha = interpolate(frame - cues.one, [0, 7], [.65, 1], clamp);
  let note = `+${2 * activeLayer - 1} ${activeLayer === 1 ? 'tile' : 'tiles'}`;
  if (counting) {
    note = frame >= cues.corner ? '1 shared corner' : frame >= cues.column ? '4 down' : '4 across';
  }
  return <div className="proof" style={{opacity: alpha}}>
    <Sequence from={cues.one} layout="none">
      <OffthreadVideo className="manim" src={staticFile('math/proof.mp4')}
        trimBefore={cues.one} muted style={{transform: `scale(${pulse})`}} />
    </Sequence>
    <div className="board-meta">
      <div className="layer-note"><i style={{background: colors[activeLayer - 1]}} />{note}</div>
      <div>{activeLayer} × {activeLayer}</div>
    </div>
    <div className="board-bottom">
      {formula ? <div className="formula" style={{opacity: formulaIn, transform: `translateY(${(1 - formulaIn) * 13}px)`}}>
        1 + 3 + 5 + ⋯ + (2<i>n</i> − 1) = <strong><i>n</i>²</strong>
      </div> : frame >= cues.corner && frame < cues.restore ? <span className="corner-sum">4 + 4 − 1 = 7</span> : null}
    </div>
  </div>;
};

export default function Board({timeline, shot}: BoardProps) {
  return shot.id === 'hook' ? <Hook answer={timeline.cues.answer} /> : <Proof timeline={timeline} />;
}
