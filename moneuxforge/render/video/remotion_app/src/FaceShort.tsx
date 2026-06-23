import React from "react";
import { AbsoluteFill, Audio, Img, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";

type Beat = { t: number; vo: string; on_screen: string; image?: string };

type Props = {
  hook_3s: string;
  beats: Beat[];
  broll_keywords: string[];
  duration_sec: number;
  audio_path: string;
};

const COLORS = ["#111111", "#24211c", "#3a342b", "#171615"];

const BeatScene: React.FC<{ beat: Beat; colorFallback: string; durationInFrames: number }> = ({
  beat,
  colorFallback,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  // slow Ken Burns zoom so a static illustration doesn't feel like a flat slide
  const scale = interpolate(frame, [0, durationInFrames], [1, 1.08], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: colorFallback }}>
      {beat.image ? (
        <Img
          src={staticFile(beat.image)}
          style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${scale})` }}
        />
      ) : null}
      <AbsoluteFill
        style={{ background: "linear-gradient(180deg, rgba(17,17,17,0.12) 0%, rgba(17,17,17,0.78) 100%)" }}
      />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 80 }}>
        <div
          style={{
            color: "#f5f1e8",
            fontSize: 64,
            fontWeight: 800,
            textAlign: "center",
            fontFamily: "Helvetica, Arial, sans-serif",
            lineHeight: 1.3,
            textShadow: "0 2px 16px rgba(0,0,0,0.5)",
          }}
        >
          {beat.on_screen}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const FaceShort: React.FC<Props> = ({ beats, duration_sec, audio_path }) => {
  const { fps } = useVideoConfig();
  const sortedBeats = [...beats].sort((a, b) => a.t - b.t);

  return (
    <AbsoluteFill style={{ backgroundColor: "#111111" }}>
      {audio_path ? <Audio src={staticFile(audio_path)} /> : null}
      {sortedBeats.map((beat, i) => {
        const startFrame = Math.round(beat.t * fps);
        const nextT = sortedBeats[i + 1]?.t ?? duration_sec;
        const endFrame = Math.round(nextT * fps);
        const beatDuration = Math.max(1, endFrame - startFrame);
        return (
          <Sequence key={i} from={startFrame} durationInFrames={beatDuration}>
            <BeatScene beat={beat} colorFallback={COLORS[i % COLORS.length]} durationInFrames={beatDuration} />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};
