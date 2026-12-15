import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <OffthreadVideo className="rope-diagram" src={staticFile('math/proof.mp4')} muted/>;
}
