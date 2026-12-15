import {OffthreadVideo, staticFile} from 'remotion';

export default function Diagram() {
  return <OffthreadVideo src={staticFile('math/proof.mp4')} muted/>;
}
