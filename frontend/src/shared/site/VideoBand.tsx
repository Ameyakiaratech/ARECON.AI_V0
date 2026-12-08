/* Full-width looping video band, placed directly under a page's opening content.
   It autoplays muted and loops. The pause toggle lets visitors stop moving content, as WCAG requires. */
import { useRef, useState } from "react";
import "../../styles/video-band.css";

interface VideoBandProps {
  src: string;
  label: string;
}

export function VideoBand({ src, label }: VideoBandProps) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(true);

  const toggle = () => {
    const video = videoRef.current;
    if (!video) return;
    if (video.paused) {
      void video.play();
      setPlaying(true);
    } else {
      video.pause();
      setPlaying(false);
    }
  };

  return (
    <section className="vb" aria-label={label}>
      <video ref={videoRef} src={src} autoPlay muted loop playsInline preload="auto" aria-label={label} />
      <button type="button" className="vb__toggle" aria-label={playing ? "Pause video" : "Play video"} aria-pressed={!playing} onClick={toggle}>
        <span className={playing ? "vb__icon vb__icon--pause" : "vb__icon vb__icon--play"} aria-hidden="true" />
      </button>
    </section>
  );
}
