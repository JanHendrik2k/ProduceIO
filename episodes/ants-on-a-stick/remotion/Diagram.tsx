import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <OffthreadVideo className="ants-diagram" src={staticFile('math/proof.mp4')} muted/>;
}
