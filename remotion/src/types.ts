export type Word = {text: string; from: number; to: number};
export type Shot = {id: string; cue: string; title: string; pose: string; direction: string};

export type Timeline = {
  episodeId: string;
  title: string;
  duration: number;
  fps: number;
  width: number;
  height: number;
  voiceFrom: number;
  voiceEnvelope?: number[];
  cueFrames: number;
  captionWidth: number;
  captionFontSize: number;
  cues: Record<string, number>;
  shots: Shot[];
  poses: string[];
  captions: {from: number; to: number; lines: Word[][]}[];
};

export type BoardProps = {timeline: Timeline; shot: Shot};
export type LayoutProps = {timeline: Timeline};
