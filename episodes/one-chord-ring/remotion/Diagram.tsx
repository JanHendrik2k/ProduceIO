import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <div className="chord-ring-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted/>
  </div>;
}
