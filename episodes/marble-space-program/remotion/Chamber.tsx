import {useCurrentFrame} from 'remotion';
import type {BoardProps} from '../../../remotion/src/types';

const amber = '#ffb84a';
const cream = '#ffeac0';
const cyan = '#64c8ff';
const mint = '#94f4d4';
const contact = 550;
const soloRise = 154;
const center = 420;
const marbleRadius = 38;
const heavyRadius = 82;
const fallFrames = 21;
const floorImpactFrame = fallFrames - 1;
const gravity = 2 * soloRise / fallFrames ** 2;
const floorVelocity = gravity * floorImpactFrame;

function heavyPosition(fallFrame: number) {
  const contactY = contact + marbleRadius + heavyRadius;
  const reboundTime = fallFrames - floorImpactFrame;
  const rebound = floorVelocity * reboundTime - gravity * reboundTime ** 2 / 2;
  const floorCenter = contactY + rebound;
  const timeAfterFloor = fallFrame - floorImpactFrame;
  const y = timeAfterFloor < 0
    ? floorCenter - gravity * (floorImpactFrame ** 2 - fallFrame ** 2) / 2
    : floorCenter - floorVelocity * timeAfterFloor + gravity * timeAfterFloor ** 2 / 2;
  return {y, floor: floorCenter + heavyRadius};
}

const clamp = (value: number) => Math.max(0, Math.min(1, value));
const easeOut = (value: number) => 1 - (1 - clamp(value)) ** 3;
const roundTrip = (phase: number) => 1 - (1 - clamp(phase)) ** 2;

function Orb({x, y, r, heavy = false, turn = 0, squash = 0, opacity = 1}: {
  x: number; y: number; r: number; heavy?: boolean; turn?: number; squash?: number; opacity?: number;
}) {
  return <g opacity={opacity}
    transform={`translate(${x} ${y}) scale(${1 + squash * .5} ${1 - squash})`}>
    <circle r={r * 1.6} fill={heavy ? 'url(#heavy-bloom)' : 'url(#marble-bloom)'}/>
    <circle r={r} fill={heavy ? 'url(#heavy-material)' : 'url(#marble-material)'}/>
    <g transform={`rotate(${turn})`}>
      <ellipse rx={r * .9} ry={r * .44} fill="none" stroke={heavy ? '#a2e5fb' : '#fff1bc'}
        opacity={heavy ? .21 : .36} strokeWidth={heavy ? 1.9 : 1.5}/>
      <path d={`M ${-.90 * r} ${-.22 * r} Q ${-.17 * r} ${.28 * r} ${.96 * r} ${.27 * r}`}
        stroke={heavy ? '#071728' : '#9d3a0a'} fill="none" strokeWidth={heavy ? 4 : 2} opacity=".44"/>
    </g>
    <circle r={r - .6} fill="none" stroke={heavy ? '#96dfff' : '#ffdb9b'} opacity=".64" strokeWidth="1.2"/>
    <ellipse cx={-.34 * r} cy={-.43 * r} rx={.28 * r} ry={.12 * r} fill="#fffef2"
      opacity={heavy ? '.52' : '.73'} transform={`rotate(-27 ${-.34 * r} ${-.43 * r})`} filter="url(#soft-sheen)"/>
  </g>;
}

function Palette() {
  return <defs>
    <radialGradient id="marble-material" cx="31%" cy="24%" r="78%">
      <stop stopColor="#fff9d8"/><stop offset=".26" stopColor="#ffd888"/>
      <stop offset=".53" stopColor="#f39d31"/><stop offset=".83" stopColor="#984018"/>
      <stop offset=".96" stopColor="#6b220f"/><stop offset="1" stopColor="#fdc46a"/>
    </radialGradient>
    <radialGradient id="heavy-material" cx="31%" cy="22%" r="79%">
      <stop stopColor="#cbf5ff"/><stop offset=".22" stopColor="#68b8df"/>
      <stop offset=".56" stopColor="#29678e"/><stop offset=".85" stopColor="#102841"/>
      <stop offset=".96" stopColor="#09172a"/><stop offset="1" stopColor="#83cfff"/>
    </radialGradient>
    <radialGradient id="marble-bloom"><stop stopColor="#ff9347" stopOpacity=".37"/>
      <stop offset="1" stopColor="#ff9347" stopOpacity="0"/></radialGradient>
    <radialGradient id="heavy-bloom"><stop stopColor="#63bcff" stopOpacity=".16"/>
      <stop offset="1" stopColor="#63bcff" stopOpacity="0"/></radialGradient>
    <radialGradient id="room-light" cx="50%" cy="64%" r="71%">
      <stop stopColor="#18304d"/><stop offset=".6" stopColor="#0e1c31"/><stop offset="1" stopColor="#080d1a"/>
    </radialGradient>
    <radialGradient id="planet-fill" cx="62%" cy="0%" r="91%">
      <stop stopColor="#a6baff"/><stop offset=".18" stopColor="#456dc7"/>
      <stop offset=".54" stopColor="#15366e"/><stop offset=".86" stopColor="#0c1834"/><stop offset="1" stopColor="#060b18"/>
    </radialGradient>
    <linearGradient id="platform" x1="0" x2="0" y1="0" y2="1">
      <stop stopColor="#263b51"/><stop offset=".5" stopColor="#121e33"/><stop offset="1" stopColor="#090d1a"/>
    </linearGradient>
    <linearGradient id="launch-trail" x1="0" x2="0" y1="0" y2="1">
      <stop stopColor="#fff3be" stopOpacity=".94"/><stop offset=".35" stopColor="#ffa84b" stopOpacity=".64"/>
      <stop offset="1" stopColor="#df691b" stopOpacity="0"/>
    </linearGradient>
    <linearGradient id="space-trail">
      <stop stopColor="#fc9d41" stopOpacity="0"/><stop offset="1" stopColor="#ffdb8f" stopOpacity=".9"/>
    </linearGradient>
    <pattern id="wall-grid" width="42" height="42" patternUnits="userSpaceOnUse">
      <path d="M42 0H0V42" fill="none" stroke="#95b3db" strokeOpacity=".09" strokeWidth="1"/>
    </pattern>
    <pattern id="dust-texture" width="7" height="7" patternUnits="userSpaceOnUse">
      <path d="M0 1.5H7 M1 0V7" stroke="#b5d3ff" strokeOpacity=".035" strokeWidth=".8"/>
    </pattern>
    <filter id="soft-sheen"><feGaussianBlur stdDeviation="2.3"/></filter>
  </defs>;
}

function Platform({x, y, width, color}: {x: number; y: number; width: number; color: string}) {
  return <g transform={`translate(${x} ${y})`}>
    <ellipse cy="18" rx={width * .58} ry="24" fill={color} opacity=".10"/>
    <path d={`M${-width / 2} 1 L${-width / 2 + 21} 24 H${width / 2 - 21} L${width / 2} 1Z`}
      fill="url(#platform)" stroke="#607b9b" strokeOpacity=".5"/>
    <ellipse rx={width / 2} ry="15" fill="#192942" stroke="#456481" strokeWidth="1.5"/>
    <ellipse rx={width * .35} ry="8" fill="#101a30" stroke={color} strokeOpacity=".62" strokeWidth="1.4"/>
    <ellipse rx={width * .22} ry="4" fill="none" stroke={color} strokeOpacity=".33"/>
    <path d={`M${-width * .42} 8 Q0 20 ${width * .42} 8`} fill="none"
      stroke={color} strokeOpacity=".73" strokeWidth="2.4"/>
  </g>;
}

function Pulse({frame, y, color, wide = false}: {frame: number; y: number; color: string; wide?: boolean}) {
  if (frame < 0 || frame > 24) return null;
  const phase = easeOut(frame / 24);
  return <g opacity={(1 - phase) ** 1.3}>
    <ellipse cx={center} cy={y} rx={20 + (wide ? 226 : 153) * phase} ry={3 + 36 * phase}
      fill="none" stroke={color} strokeWidth="3"/>
    <ellipse cx={center} cy={y} rx={11 + 110 * phase} ry={3 + 14 * phase}
      fill="none" stroke="#fff4e7" strokeWidth="1.5"/>
    {Array.from({length: 11}, (_, i) => {
      const direction = Math.PI + i * Math.PI / 10;
      const distance = 25 + 149 * phase + (i % 3) * 13;
      return <circle key={i} cx={center + Math.cos(direction) * distance}
        cy={y + Math.sin(direction) * distance * .55} r={i % 2 ? 2.1 : 3.6} fill={color}/>;
    })}
  </g>;
}

function Measure({y, label, color, prominent = false, opacity = 1}: {
  y: number; label: string; color: string; prominent?: boolean; opacity?: number;
}) {
  return <g opacity={opacity} role="presentation">
    <line x1="160" y1={y} x2="657" y2={y} stroke={color} strokeWidth={prominent ? 2.8 : 1.7}
      strokeOpacity={prominent ? '.85' : '.55'} strokeDasharray="7 8"/>
    <path d={`M659 ${y - 9}V${y + 9}`} fill="none" stroke={color} strokeWidth="3"/>
    <text x="674" y={y + (prominent ? 16 : 11)} fontSize={prominent ? 51 : 30} fill={color}
      textAnchor="start" className="marble-svg-measure">{label}</text>
  </g>;
}

function Rails({accent}: {accent: string}) {
  return <g>
    <rect width="840" height="800" fill="url(#room-light)"/>
    <rect x="59" y="61" width="722" height="682" fill="url(#wall-grid)"/>
    <rect width="840" height="800" fill="url(#dust-texture)"/>
    <path d="M421 79V738" stroke="#6b94ba" strokeWidth="1" strokeDasharray="4 12" opacity=".52"/>
    <path d="M81 112v-26h26 M733 86h26v26 M81 701v27h27 M732 728h27v-27"
      stroke={accent} strokeOpacity=".42" strokeWidth="2" fill="none"/>
    {[123, 717].map((x) => <g key={x}>
      <path d={`M${x} 123V694`} stroke="#6383a9" strokeWidth="1.2" opacity=".38"/>
      {Array.from({length: 22}, (_, i) => <path key={i} d={`M${x - 5} ${139 + 25 * i}h${i % 5 ? 10 : 18}`}
        stroke="#80a1c2" strokeOpacity={i % 5 ? '.29' : '.64'} strokeWidth="1.4"/>)}
    </g>)}
  </g>;
}

function Space({frame}: {frame: number}) {
  const flight = easeOut(frame / 48);
  const x = 178 + 382 * flight;
  const y = 599 - 339 * flight;
  return <g>
    <rect width="840" height="800" fill="#080d22"/>
    {Array.from({length: 74}, (_, i) => {
      const starX = (157 * i + i * i * 23 + 109 - frame * (i % 4 + 1) * .36 + 1680) % 840;
      const starY = (127 * i + i * i * 17 + 175) % 800;
      return <circle key={i} cx={starX} cy={starY} r={.8 + (i % 6) * .43}
        fill={i % 3 ? '#d3e7ff' : '#fddd9c'} opacity={.22 + i % 7 * .09}/>;
    })}
    <path d="M -40 694 C 213 411 534 432 894 671 V834 H-40Z" fill="url(#planet-fill)"/>
    <path d="M -40 694 C 213 411 534 432 894 671" stroke="#9cc6ff" strokeWidth="15"
      opacity=".22" fill="none" filter="url(#soft-sheen)"/>
    <path d="M -40 694 C 213 411 534 432 894 671" stroke="#cdd7ff" strokeWidth="2" opacity=".8" fill="none"/>
    <path d={`M-105 817 Q ${x - 286} ${y + 110} ${x} ${y}`} stroke="url(#space-trail)"
      opacity=".60" strokeWidth="21" fill="none" filter="url(#soft-sheen)"/>
    <path d={`M-105 817 Q ${x - 290} ${y + 115} ${x} ${y}`} stroke="url(#space-trail)"
      strokeWidth="4" fill="none"/>
    <Orb x={x} y={y} r={68} turn={44 + frame * 3.2}/>
    <g transform={`translate(${x - 7} ${y - 7}) rotate(-12)`} opacity={easeOut((frame - 6) / 9)}>
      <path d="M-53 -13H53V-4H44V10H35V17H14V10H6V0H-6V10H-14V17H-35V10H-44V-4H-53Z"
        fill="#090f1b" stroke="#ffe7a7" strokeWidth="1.6"/>
      <path d="M-35 -8h15v4h-5v4h-4v4h-5z M18 -8h15v4h-5v4h-4v4h-5z" fill="#fff5cf"/>
    </g>
    <text x="420" y="688" className="marble-svg-status" fill="#cfddff" textAnchor="middle" fontSize="29">
      IMAGINARY ORBIT
    </text>
  </g>;
}

export default function Chamber({timeline}: BoardProps) {
  const frame = useCurrentFrame();
  const c = timeline.cues;
  const inSpace = frame >= c.space;
  const launching = frame >= c.launch;
  const stacked = frame >= c.stack;
  const solo = frame >= c.solo;
  const elapsed = frame - (stacked ? c.stack : solo ? c.solo : c.open);
  const toFirstImpact = fallFrames;
  const toStackedImpact = 43;
  const falling = stacked ? clamp((elapsed - 22) / toFirstImpact) : clamp(elapsed / toFirstImpact);
  const soloApex = toFirstImpact * 2;
  const soloRebound = roundTrip((elapsed - toFirstImpact) / toFirstImpact);
  const hookFall = easeOut(frame / (c.solo - 3));
  const dropY = contact - soloRise * (1 - falling ** 2);
  const ballY = stacked ? dropY
    : solo ? elapsed < toFirstImpact ? dropY : contact - soloRise * soloRebound
      : contact - soloRise - 205 * (1 - hookFall);
  const heavy = heavyPosition(falling * fallFrames);
  const guessing = frame >= c.guess && frame < c.replay;
  const guessIn = easeOut((frame - c.guess) / 9);
  const hit = frame - (stacked ? c.stack + toStackedImpact : c.solo + toFirstImpact);
  const accent = stacked && !launching ? cyan : amber;
  const apexTime = c.height + 12;
  const liftFraction = roundTrip((frame - c.launch) / (apexTime - c.launch));
  const stageUnit = 48;
  const launchBase = 644;
  const launchY = launchBase - 9 * stageUnit * liftFraction;
  const result = easeOut((frame - c.height) / 10);
  const controlLabel = easeOut((elapsed - soloApex + 7) / 12);
  const focus = .88 + .12 * Math.sin((frame - c.stack) / 17);
  const floorSquash = hit === -1 ? .06 : 0;
  const splash = hit >= 0 ? Math.max(0, 1 - hit / 6) : 0;

  return <svg viewBox="0 0 840 800" width="840" height="800" aria-hidden>
    <Palette/>
    {inSpace ? <Space frame={frame - c.space}/> : <>
      <Rails accent={accent}/>
      {launching ? <>
        <Platform x={center} y={launchBase + 29} width={320} color={amber}/>
        <line x1="160" y1={launchBase} x2="655" y2={launchBase} stroke="#7891a6"
          strokeWidth="1.7" strokeDasharray="4 8"/>
        <Measure y={launchBase - stageUnit} label="1×" color={cyan}/>
        <Measure y={launchBase - stageUnit * 9} label="9×" color={amber} prominent opacity={result}/>
        <path d={`M${center - 25} ${launchY + 6} Q${center - 16} ${launchY + 76} ${center - 6} ${launchBase}
          H${center + 6} Q${center + 16} ${launchY + 76} ${center + 25} ${launchY + 6}Z`}
          fill="url(#launch-trail)" opacity={.9 - .5 * result}/>
        <Pulse frame={frame - c.launch} y={launchBase + 20} color={amber} wide/>
        {liftFraction > .09 && liftFraction < .98 && Array.from({length: 13}, (_, i) => {
          const y = launchY + 30 + (i * 47 + frame * 8) % Math.min(240, launchBase - launchY);
          const x = center + (i % 2 ? -1 : 1) * (11 + (i * 11) % 72) * (y - launchY) / 190;
          return <circle key={i} cx={x} cy={y} r={1.6 + (i % 4) * .5} fill={amber} opacity={.31 + (i % 4) * .13}/>;
        })}
        <Orb x={center} y={launchY} r={31 + 3 * result} turn={frame * 3.2}/>
        <g opacity={result}>
          <rect x="185" y="367" width="470" height="121" rx="20" fill="#0a1527" stroke="#846746"/>
          <text x="420" y="417" textAnchor="middle" className="marble-svg-measure" fill={cream} fontSize="38">
            3× speed → 9× height
          </text>
          <text x="420" y="456" textAnchor="middle" className="marble-svg-measure" fill="#bbd0e6" fontSize="27">
            height ∝ speed²
          </text>
        </g>
      </> : <>
        {!stacked && !solo && <>
          <ellipse cx={center} cy={ballY} rx={91 + 6 * Math.sin(frame / 9)} ry="16" fill="none"
            stroke={amber} strokeOpacity=".31" strokeWidth="1.5" transform={`rotate(-11 ${center} ${ballY})`}/>
          <ellipse cx={center} cy={ballY} rx="128" ry="27" fill="none" stroke={amber}
            strokeOpacity=".13" strokeWidth="1.5" transform={`rotate(-11 ${center} ${ballY})`}/>
        </>}
        {stacked ? <>
          <Platform x={center} y={heavy.floor} width={380} color={cyan}/>
          <Orb x={center} y={heavy.y + heavyRadius * floorSquash} r={heavyRadius} heavy
            turn={-21 + 29 * falling} squash={floorSquash}/>
          <Pulse frame={hit + 1} y={heavy.floor} color={cyan} wide/>
        </> : <Platform x={center} y={contact + 37} width={332} color={amber}/>}
        {solo && !stacked && <Measure y={contact - soloRise} label="1×" color={mint} opacity={controlLabel}/>}
        {stacked && hit >= 0 && <g opacity={focus}>
          <path d={`M257 ${contact + 38}h89 M494 ${contact + 38}h89`} stroke={amber}
            strokeWidth="1.8" strokeDasharray="7 7"/>
          <circle cx={center} cy={contact + 38} r="8" fill={cream}/>
        </g>}
        {guessing && <g opacity={guessIn}>
          {['1×', '3×', '9×'].map((answer, index) => {
            const x = 236 + 184 * index;
            return <g key={answer} transform={`translate(${x} ${242 + 10 * (1 - guessIn)})`}>
              <rect x="-75" y="-45" width="150" height="90" rx="19" fill="#0b172b" stroke="#6a92ac"/>
              <text y="15" textAnchor="middle" fill="#d4e9ff" fontSize="48" className="marble-svg-measure">{answer}</text>
            </g>;
          })}
        </g>}
        <Pulse frame={hit} y={contact + marbleRadius} color={amber}/>
        <Orb x={center} y={ballY} r={solo ? marbleRadius : marbleRadius + 30 * (1 - hookFall)} turn={-21 + frame * (stacked && hit >= 0 ? 0 : 1.9)}
          squash={(solo || stacked) ? splash * .07 : 0}/>
      </>}
    </>}
  </svg>;
}
