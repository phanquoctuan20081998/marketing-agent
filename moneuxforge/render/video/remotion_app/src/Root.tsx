import React from "react";
import { Composition } from "remotion";
import { FaceShort } from "./FaceShort";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="FaceShort"
      component={FaceShort}
      durationInFrames={30 * 22}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={{
        hook_3s: "Hook text",
        beats: [{ t: 0, vo: "", on_screen: "Hook text" }],
        broll_keywords: [] as string[],
        duration_sec: 22,
        audio_path: "",
      }}
      calculateMetadata={async ({ props }) => ({
        durationInFrames: Math.max(1, Math.round((props.duration_sec ?? 22) * 30)),
      })}
    />
  );
};
