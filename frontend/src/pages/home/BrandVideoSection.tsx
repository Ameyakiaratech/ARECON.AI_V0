/* ARECON.AI brand video. Shown at the full content width, at the video's own aspect ratio, so nothing is cropped. */
export function BrandVideoSection() {
  return (
    <section className="ax-brand-video" id="brand-video" aria-label="ARECON.AI brand video">
      <div className="container">
        <figure className="ax-brand-video__frame" data-reveal>
          <video
            className="ax-brand-video__player"
            src="/assets/video/arecon-brand-60s-v4.mp4"
            controls
            playsInline
            preload="metadata"
          >
            Your browser does not support embedded video.
          </video>
        </figure>
      </div>
    </section>
  );
}
