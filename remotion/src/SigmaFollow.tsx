import type {CSSProperties} from 'react';
import {Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {sigmaMint} from '../../assets/characters/sigma/AnimatedSigma';

export const sigmaFollowVariants = ['pop', 'underline', 'sparkle'] as const;
type Variant = typeof sigmaFollowVariants[number];

type Props = {
  variant: Variant;
  cueFrame: number;
  left: number;
  centerY: number;
};

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ease = {...clamp, easing: Easing.out(Easing.cubic)};
const star: CSSProperties = {
  background: 'currentColor',
  clipPath: 'polygon(50% 0, 65% 35%, 100% 50%, 65% 65%, 50% 100%, 35% 65%, 0 50%, 35% 35%)',
};
const pill: CSSProperties = {
  height: 64,
  boxSizing: 'border-box',
  borderRadius: 32,
  display: 'flex',
  alignItems: 'center',
  gap: 11,
  paddingInline: 20,
};

function Pop({time}: {time: number}) {
  const scale = interpolate(time, [-.23, 0, .16], [.84, 1.055, 1], ease);
  return <div style={{...pill, background: sigmaMint, color: '#0b2323', transform: `scale(${scale})`}}>
    <span aria-hidden style={{fontSize: 38, fontWeight: 500}}>+</span>
    Follow
  </div>;
}

function Underline({time}: {time: number}) {
  const rise = interpolate(time, [-.23, 0], [10, 0], ease);
  const line = interpolate(time, [-.15, 0], [0, 1], ease);
  return <div style={{position: 'relative', marginLeft: 8, transform: `translateY(${rise}px)`}}>
    Follow
    <span aria-hidden style={{position: 'absolute', left: 0, right: 0, bottom: -9, height: 3,
      borderRadius: 2, background: 'currentColor', transformOrigin: 'left', transform: `scaleX(${line})`}}/>
  </div>;
}

function Sparkle({time}: {time: number}) {
  const reveal = interpolate(time, [-.23, 0], [100, 0], ease);
  const flash = interpolate(time, [-.04, 0, .34], [0, 1, 0], clamp);
  const drift = interpolate(time, [0, .34], [0, 10], ease);
  return <div style={{position: 'relative'}}>
    <div style={{...pill, border: `2px solid ${sigmaMint}99`,
      background: `${sigmaMint}0c`, clipPath: `inset(0 ${reveal}% 0 0 round 32px)`}}>
      <span aria-hidden style={{...star, width: 24, height: 24}}/>
      Follow
    </div>
    <span aria-hidden style={{...star, position: 'absolute', width: 22, height: 22,
      right: -7 - drift, top: -9 - drift, opacity: flash}}/>
    <span aria-hidden style={{...star, position: 'absolute', width: 11, height: 11,
      right: 11 + drift, top: -14 - drift, opacity: .8 * flash}}/>
  </div>;
}

const treatments = {pop: Pop, underline: Underline, sparkle: Sparkle};

export function SigmaFollowMotion({variant, time, left, centerY}: Omit<Props, 'cueFrame'> & {time: number}) {
  if (time < -.23 || time >= 1.66) return null;

  const opacity = interpolate(time, [-.23, -.04, 1.37, 1.66], [0, 1, 1, 0], clamp);
  const Treatment = treatments[variant];
  return <div style={{position: 'absolute', left, top: centerY, transform: 'translateY(-50%)',
    color: sigmaMint, fontFamily: 'Inter Display, sans-serif', fontSize: 42, fontWeight: 700,
    letterSpacing: '-.02em', lineHeight: 1, whiteSpace: 'nowrap', pointerEvents: 'none', opacity}}>
    <Treatment time={time}/>
  </div>;
}

// Place the existing episode chime on cueFrame to match the visual accent.
export default function SigmaFollow({cueFrame, ...placement}: Props) {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  return <SigmaFollowMotion {...placement} time={(frame - cueFrame) / fps}/>;
}
