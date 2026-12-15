import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <div className="missing-square-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted
      style={{display: 'block', width: '100%', height: '100%'}}/>
  </div>;
}
