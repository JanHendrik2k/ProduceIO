import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <div className="schooten-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted
      style={{width: '100%', height: '100%'}}/>
  </div>;
}
