import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <OffthreadVideo className="lockers-diagram" src={staticFile('math/proof.mp4')} muted/>;
}
