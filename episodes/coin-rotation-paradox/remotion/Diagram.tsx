import {OffthreadVideo, staticFile} from 'remotion';
import './style.css';

export default function Diagram() {
  return <div className="coin-diagram">
    <OffthreadVideo src={staticFile('math/proof.mp4')} muted
      style={{width: '100%', height: '100%'}}/>
  </div>;
}
