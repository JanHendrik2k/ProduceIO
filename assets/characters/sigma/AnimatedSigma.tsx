export type SigmaGaze = {x: number; y: number};
export type SigmaMood = 'idle' | 'curious' | 'happy';
export const sigmaMint = '#75d6bb';

export type AnimatedSigmaProps = {
  frame: number;
  fps: number;
  level?: number;
  gaze?: SigmaGaze;
  mood?: SigmaMood;
  emphasis?: number;
  className?: string;
  blink?: number;
};

const eyeCenters = [65, 82] as const;
const ink = '#173137';
const smile = {
  idle: 'M69 57q4.5 4 9 0',
  curious: 'M70 57.5q3.5 1.4 7 0',
  happy: 'M68.5 56.6q5 5.6 10 0',
} satisfies Record<SigmaMood, string>;

const unit = (value: number) => Math.min(1, Math.max(0, value));
const signed = (value: number) => Math.min(1, Math.max(-1, value));

export default function AnimatedSigma({
  frame,
  fps,
  level = 0,
  gaze = {x: 2 / 3, y: 1 / 2},
  mood = 'idle',
  emphasis = 0,
  className,
  blink,
}: AnimatedSigmaProps) {
  const time = frame / fps;
  const energy = unit(level);
  const accent = unit(emphasis);
  const horizontal = signed(gaze.x);
  const vertical = signed(gaze.y);

  const blinkPhase = (time + 0.8) % 3.9;
  const blinkAmount = blink ?? unit(1 - Math.abs(blinkPhase - 3.7) / 0.105);
  const eyeHeight = 1 - 0.94 * unit(blinkAmount);
  const poseTilt = mood === 'curious' ? 4 * horizontal : mood === 'happy' ? -3 : 0;
  const float = Math.sin(time * Math.PI * 1.1) * 1.55;
  const squash = Math.sin(time * Math.PI * 1.1) * 0.008 + 0.025 * accent;
  const form = `translate(0 ${float - accent * 4}) translate(80 97)
    rotate(${poseTilt + Math.sin(time * Math.PI * 0.82) * 0.75})
    scale(${1 - squash} ${1 + squash}) translate(-80 -97)`;

  const vowel = (1 + Math.sin(time * Math.PI * 6.4)) / 2;
  const mouthOpacity = unit(energy * 6);
  const mouthWidth = 2.2 + energy * (1.9 + 2.5 * vowel);
  const mouthHeight = 0.5 + energy * (3.9 - 1.8 * vowel);

  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      width="100%"
      height="100%"
      viewBox="0 0 160 180"
      role="img"
      aria-label="Animated Sigma narrator"
      className={className}
    >
      <g transform={form}>
        <path
          d="M116 57H45l40 39-40 40h71"
          fill="none"
          stroke={sigmaMint}
          strokeWidth={17}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <g transform={`translate(0 45) scale(1 ${eyeHeight}) translate(0 -45)`}>
          {eyeCenters.map((center) => (
            <g key={center}>
              <circle cx={center} cy={45} r={6.5} fill="#f6faf5" />
              <circle
                cx={center + 3 * horizontal}
                cy={45 + 2 * vertical}
                r={2.85}
                fill={ink}
              />
            </g>
          ))}
        </g>
        <path
          d={smile[mood]}
          fill="none"
          stroke={ink}
          strokeWidth={2.4}
          strokeLinecap="round"
          opacity={1 - mouthOpacity}
        />
        <ellipse
          cx={73.5}
          cy={57.8}
          rx={mouthWidth}
          ry={mouthHeight}
          fill={ink}
          opacity={mouthOpacity}
        />
      </g>
    </svg>
  );
}
