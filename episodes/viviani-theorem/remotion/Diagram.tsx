import {Easing, interpolate, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import type {BoardProps} from '../../../remotion/src/types';

export default function Diagram({timeline}: Pick<BoardProps, 'timeline'>) {
  const frame = useCurrentFrame();
  const stack = timeline.cues.stack;
  // Leave the triangle centered until the stack needs room on its right.
  const offset = interpolate(frame, [stack, stack + 22], [115, 0], {
    easing: Easing.inOut(Easing.cubic),
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  return <div className="viviani-diagram" style={{transform: `translateX(${offset}px)`}}>
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted
      style={{width: '100%', height: '100%'}}/>
  </div>;
}
