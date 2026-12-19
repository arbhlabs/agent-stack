import React from 'react';
import {Composition} from 'remotion';
import {Reel, ReelProps} from './Reel';
import timeline from './timeline.json';

export const RemotionRoot: React.FC = () => {
  const durationInFrames = Math.round(timeline.total * timeline.fps);
  return (
    <Composition
      id="Reel"
      component={Reel}
      durationInFrames={durationInFrames}
      fps={timeline.fps}
      width={timeline.width}
      height={timeline.height}
      defaultProps={{layer: 'all'} as ReelProps}
    />
  );
};
