import {AbsoluteFill, Easing, Img, OffthreadVideo, Sequence, interpolate, spring, staticFile,
  useCurrentFrame} from 'remotion';
import {Captions} from '../../../../remotion/src/index';
import type {LayoutProps, Shot, Timeline} from '../../../../remotion/src/types';
import palette from '../../palette-rhythm.json';
import './style.css';

const terms = [1, 3, 5, 7];
const beats = ['beat-one', 'beat-three', 'beat-five', 'beat-seven'];
const layers = ['one', 'three', 'five', 'seven'];
const slide = Easing.out(Easing.cubic);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
type FrameProps = {timeline: Timeline; frame: number};

const ramp = (frame: number, start: number, length: number) =>
  interpolate(frame, [start, start + length], [0, 1], {...clamp, easing: slide});

const tween = (start: number, end: number, blend: number) => start + (end - start) * blend;

function Opening({timeline, frame}: FrameProps) {
  const active = Math.max(0, beats.findLastIndex((id) => frame >= timeline.cues[id]));
  const start = active === 0 ? 0 : timeline.cues[beats[active]];
  const arrival = spring({
    fps: timeline.fps, frame: frame - start, durationInFrames: 13,
    config: {damping: 16, mass: .75, stiffness: 180},
  });
  const shade = palette.tiles[active];
  return <div className="rh-opening">
    <div className="rh-number-field" style={{backgroundColor: shade}}>
      <div className="rh-halftone" />
      <div className="rh-count-line" style={{transform: 'translateX(' + (-32 + arrival * 24) + 'px)'}} />
      <div className="rh-digit" style={{
        color: active === 1 || active === 3 ? palette.ink : palette.paper,
        transform: 'translateX(' + (112 * (1 - arrival)) + 'px) rotate(' +
          (-12 * (1 - arrival) - 4) + 'deg) scale(' + (.83 + .17 * arrival) + ')',
      }}>{terms[active]}</div>
      <div className="rh-streak" style={{transform: 'translateX(' + (1220 * arrival) + 'px) skewX(-23deg)'}} />
    </div>
    <div className="rh-running-sum" aria-label="One plus three plus five plus seven">
      {terms.map((term, index) => <span key={term} style={{opacity: index <= active ? 1 : .22}}>
        {index > 0 && <i>+</i>}{term}
      </span>)}
    </div>
  </div>;
}

function Answer({timeline, frame, question}: FrameProps & {question: boolean}) {
  const {cues} = timeline;
  const reveal = ramp(frame, cues.answer, 12);
  const grid = ramp(frame, cues.square, 13);
  return <div className={'rh-answer' + (question ? ' rh-question' : '')}>
    <div className="rh-answer-panel">
      <div className="rh-halftone" />
      <div className="rh-answer-number" style={{
        transform: 'translateY(' + (65 * (1 - reveal)) + 'px) rotate(' + (-7 + 7 * reveal) + 'deg)',
        opacity: 1 - grid,
      }}>16</div>
      <div className="rh-preview-grid" style={{
        transform: 'scale(' + (.78 + grid * .22) + ') rotate(' + (10 * (1 - grid)) + 'deg)',
        opacity: grid,
      }}>
        {Array.from({length: 16}, (_, index) => <span key={index} />)}
      </div>
    </div>
    <div className="rh-answer-strip" style={{opacity: reveal}}>
      <span>1 + 3 + 5 + 7</span>
      <strong style={{transform: 'translateX(' + (24 * (1 - grid)) + 'px)'}}>
        {frame >= cues.square ? '= 4 × 4' : '= 16'}
      </strong>
    </div>
  </div>;
}

const frameSquare = (index: number) => {
  const zoom = [1.65, 1.44, 1.2, 1.02][index];
  const shift = (3 - index) * 65.5;
  return {zoom, x: shift * zoom, y: (12 - shift) * zoom};
};

function camera({timeline, frame}: FrameProps, index: number) {
  const {cues} = timeline;
  const target = frameSquare(index);
  const previous = frameSquare(Math.max(0, index - 1));
  const beat = cues[layers[index]];
  const zoomOut = ramp(frame, beat, 14);
  const pulse = Math.sin(Math.PI * zoomOut) * .035;
  const pushIn = ramp(frame, cues.row, 10) * (1 - ramp(frame, cues.restore, 12));
  return {
    scale: tween(previous.zoom, target.zoom, zoomOut) + pulse + .08 * pushIn,
    x: tween(previous.x, target.x, zoomOut) - 24 * pushIn,
    y: tween(previous.y, target.y, zoomOut) + 22 * pushIn,
  };
}

function Proof({timeline, frame, explaining, closing}: FrameProps & {explaining: boolean; closing: boolean}) {
  const {cues} = timeline;
  const layer = layers.filter((id) => frame >= cues[id]).length;
  const index = Math.max(0, layer - 1);
  const motion = camera({timeline, frame}, index);
  const resolving = ramp(frame, cues.restore, 15);
  const size = layer + ' × ' + layer;
  const symbolIn = ramp(frame, cues.formula, 12);
  const equation = [
    {label: '4', cue: cues.row}, {label: '+ 4', cue: cues.column},
    {label: '− 1', cue: cues.corner}, {label: '= 7', cue: cues.corner + timeline.cueFrames},
  ];
  return <>
    {!closing && <div className="rh-board-label">
      <div>{explaining ? 'The new layer' : layer > 0 ? '+' + terms[index] + ' ' + (layer === 1 ? 'tile' : 'tiles') : ''}</div>
      {layer > 0 && <strong>{size}</strong>}
    </div>}
    <div className="rh-proof-viewport" style={{
      transform: 'translateY(' + (-92 * resolving) + 'px) scale(' + (1 - .23 * resolving) + ') ' +
        'rotate(' + (-3 * resolving) + 'deg)',
    }}>
      <Sequence from={cues.build} layout="none">
        <OffthreadVideo src={staticFile('math/proof.mp4')} trimBefore={cues.build} muted
          className="rh-proof-video" style={{
            transform: 'translate(' + motion.x + 'px, ' + motion.y + 'px) scale(' + motion.scale + ')',
          }} />
      </Sequence>
    </div>
    {explaining && <div className="rh-border-equation">
      <div className="rh-border-label">{frame >= cues.corner ? 'Shared corner' : frame >= cues.column ? 'Row + column' : 'One row'}</div>
      <div className="rh-equation-beats">
        {equation.map(({label, cue}) => <span key={label} style={{
          opacity: ramp(frame, cue, 6),
          transform: 'translateY(' + (28 * (1 - ramp(frame, cue, 6))) + 'px)',
        }}>{label}</span>)}
      </div>
    </div>}
    {closing && <div className="rh-identity" style={{opacity: resolving}}>
      <div className="rh-series">1 + 3 + 5 + ⋯ + (2<i>n</i> − 1)</div>
      <div className="rh-result" style={{
        opacity: symbolIn, transform: 'translateY(' + (54 * (1 - symbolIn)) + 'px) scale(' + (.94 + .06 * symbolIn) + ')',
      }}>= <i>n</i><sup>2</sup></div>
    </div>}
  </>;
}

function Reaction({timeline, shot, frame}: FrameProps & {shot: Shot}) {
  const start = shot.id === 'question' ? timeline.cues.answer : timeline.cues[shot.cue];
  const arrival = spring({fps: timeline.fps, frame: frame - start,
    durationInFrames: 17, config: {damping: 17, stiffness: 160, mass: .8}});
  return <div className={'rh-reaction rh-' + shot.pose} style={{
    transform: 'translate(' + (150 * (1 - arrival)) + 'px, ' + (40 * (1 - arrival)) + 'px) ' +
      'rotate(' + (9 * (1 - arrival) - 5) + 'deg)',
    opacity: Math.min(1, arrival * 2.5),
  }}>
    <div className="rh-reaction-disc" />
    <Img src={staticFile('character/' + shot.pose + '.png')} />
  </div>;
}

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const shot = timeline.shots.findLast(({cue}) => frame >= timeline.cues[cue])!;
  const sinceCut = frame - timeline.cues[shot.cue];
  const opening = shot.id === 'hook';
  const answer = shot.id === 'answer' || shot.id === 'question';
  const closing = shot.id === 'recap' || shot.id === 'formula';
  const wipe = ['answer', 'build', 'explain', 'recap'].includes(shot.id) && sinceCut < 10;
  const headingIn = opening ? 1 : ramp(sinceCut, 0, 9);

  return <AbsoluteFill className={'rhythm' + (closing ? ' rh-closing' : '')}>
    <div className="rh-paper-grid" />
    <div className="rh-brand"><span />NOVA <i /> THE CURIOSITY LAB</div>
    <div className="rh-heading" style={{transform: 'translateY(' + (22 * (1 - headingIn)) + 'px)',
      opacity: .55 + .45 * headingIn}}>{shot.title}</div>
    {opening ? <Opening timeline={timeline} frame={frame} />
      : answer ? <Answer timeline={timeline} frame={frame} question={shot.id === 'question'} />
      : <Proof timeline={timeline} frame={frame} explaining={shot.id === 'explain'} closing={closing} />}
    {!opening && !closing && <Reaction timeline={timeline} shot={shot} frame={frame} />}
    <Captions timeline={timeline} className="rh-caption" />
    <div className="rh-progress"><div style={{width: 100 * (frame + 1) / timeline.duration + '%'}} /></div>
    {wipe && <div className="rh-wipe" style={{
      transform: 'translateX(' + (-580 + 1920 * ramp(sinceCut, 0, 10)) + 'px) skewX(-15deg)',
    }} />}
  </AbsoluteFill>;
}
