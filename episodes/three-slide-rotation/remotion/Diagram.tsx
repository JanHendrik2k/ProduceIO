import {Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame} from 'remotion';
import type {BoardProps} from '../../../remotion/src/types';

export default function Diagram({timeline}: BoardProps) {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, 80, timeline.cues.gold], [1.46, 1.14, 1], {
    easing: Easing.inOut(Easing.cubic), extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  return <div className="tsr-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted
      style={{width: '100%', height: '100%', transform: 'scale(' + scale + ')'}} />
  </div>;
}
