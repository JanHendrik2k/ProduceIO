import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <OffthreadVideo className="josephus-diagram" muted src={staticFile('math/proof.mp4')}/>;
}
