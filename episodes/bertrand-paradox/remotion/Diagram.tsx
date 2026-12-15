import {Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame} from 'remotion';
import type {BoardProps} from '../../../remotion/src/types';

const smooth = {easing: Easing.inOut(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export default function Diagram({timeline}: BoardProps) {
  const frame = useCurrentFrame();
  const {angles, target, compare} = timeline.cues;
  const scale = interpolate(frame, [0, 65, angles, angles + 25, target + 12, target + 42, compare, compare + 30],
    [.93, 1, 1, 1.08, 1.08, 1, 1, .97], smooth);
  return <div className="bt-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted style={{
      width: '100%', height: '100%', transform: 'scale(' + scale + ')',
    }} />
  </div>;
}
