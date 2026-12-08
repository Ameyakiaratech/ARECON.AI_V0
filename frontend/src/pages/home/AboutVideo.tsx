/* Product walkthrough shown beside the About copy. It stretches to the height of the text column (see brand.css). */
export function AboutVideo() {
  return (
    <figure className="ax-about__media" data-reveal="right">
      <video
        className="ax-about__video"
        src="/assets/video/arecon-platform.mp4"
        autoPlay
        muted
        loop
        playsInline
        preload="metadata"
        aria-label="ARECON.AI product walkthrough"
      />
    </figure>
  );
}
