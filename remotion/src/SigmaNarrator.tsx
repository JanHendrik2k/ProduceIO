import {useCurrentFrame} from 'remotion';
import AnimatedSigma, {type AnimatedSigmaProps} from '../../assets/characters/sigma/AnimatedSigma';
import type {Timeline} from './types';

type NarratorProps = Omit<AnimatedSigmaProps, 'frame' | 'fps' | 'level'> & {
  timeline: Pick<Timeline, 'fps' | 'voiceFrom' | 'voiceEnvelope'>;
};

export default function SigmaNarrator({timeline, ...pose}: NarratorProps) {
  const frame = useCurrentFrame();
  const level = timeline.voiceEnvelope?.[frame - timeline.voiceFrom] ?? 0;
  return <AnimatedSigma {...pose} frame={frame} fps={timeline.fps} level={level}/>;
}
