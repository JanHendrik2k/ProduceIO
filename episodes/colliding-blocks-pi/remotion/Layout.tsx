import {AbsoluteFill, useCurrentFrame} from 'remotion';
import SigmaNarrator from '../../../remotion/src/SigmaNarrator';
import {Captions} from '../../../remotion/src/index';
import type {LayoutProps} from '../../../remotion/src/types';
import Diagram from './Diagram';

const headings = {
  blocks: ['How many', 'collisions?'],
  positions: ['Two blocks,', 'one dot'],
  reflection: ['A wedge', 'of mirrors'],
  unfold: ['Unfold', 'the bounces'],
  angle: ['How thin is', 'the wedge?'],
  result: ['The digits', 'of π'],
} as const;

const results = [
  ['1', '3'],
  ['100', '31'],
  ['10,000', '314'],
  ['1,000,000', '3,141'],
  ['100,000,000', '31,415'],
];

const unit = (value: number) => Math.min(1, Math.max(0, value));
const pulse = (frame: number, start: number) => Math.sin(Math.PI * unit((frame - start) / 21));

export default function Layout({timeline}: LayoutProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const shot = timeline.shots.findLast((item) => frame >= c[item.cue])!;
  const title = headings[shot.id as keyof typeof headings];
  const gazeCues = [
    [0, -.66, .64], [c.count, -.91, .92], [c.equal, -.53, .82],
    [c.hundred, -.87, .95], [c['thirty-one'], -.53, .8],
    [c.million, -.8, .9], [c['pi-question'], 0, .02],
    [c.track, -.78, .93], [c.stretch, -.95, .84],
    [c.mirror, -.82, .93], [c.parallel, -.48, .96],
    [c.unfold, -.66, .95], [c['half-turn'], -.41, .78],
    [c.angle, -.78, .98], [c.strict, -.87, .97], [c.result, -.46, .87],
  ];
  const gazeIndex = gazeCues.findLastIndex(([start]) => frame >= start);
  const [start, x, y] = gazeCues[gazeIndex];
  const [, beforeX, beforeY] = gazeCues[Math.max(0, gazeIndex - 1)];
  const drift = unit((frame - start) / 12);
  const emphasis = Math.max(...[c.equal, c['thirty-one'], c['pi-question'], c.straight, c.result]
    .map((cue) => pulse(frame, cue)));
  const blink = Math.max(0, ...[c['pi-question'] + 22, c.energy + 12, c['half-turn'] + 51, c.result + 43]
    .map((center) => 1 - Math.abs(frame - center) / 4));
  const final = shot.id === 'result';
  const mood = final || (frame >= c.straight && frame < c.angle) ? 'happy'
    : shot.pose === 'curious' ? 'curious' : 'idle';

  return <AbsoluteFill className="collision-episode">
    <div className="collision-brand"><span/>NOVA</div>
    <h1 className="collision-heading"><span>{title[0]}</span><span>{title[1]}</span></h1>
    <div className="collision-sigma">
      <SigmaNarrator timeline={timeline} mood={mood} emphasis={emphasis}
        gaze={{x: beforeX + (x - beforeX) * drift, y: beforeY + (y - beforeY) * drift}}
        blink={blink}/>
    </div>
    {final ? <div className="collision-results">
      <table>
        <thead><tr><th>Mass ratio</th><th>Collisions</th></tr></thead>
        <tbody>{results.map(([ratio, count], index) => <tr key={ratio}
          className={index === 3 ? 'collision-featured' : undefined}>
          <td>{ratio}<span> : 1</span></td><td>{count}</td>
        </tr>)}</tbody>
      </table>
      <div className="collision-pi"><span>π</span> = 3.14159…</div>
    </div> : <Diagram/>}
    <Captions timeline={timeline} className="collision-caption"/>
  </AbsoluteFill>;
}
