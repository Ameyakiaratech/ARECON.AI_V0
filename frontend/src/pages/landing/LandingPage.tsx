/* Full-screen welcome film. It plays once, muted, with no player controls. When it ends, or if it cannot play,
   the visitor is taken to the home page. The Explore button does the same on demand. */
const HOME_URL = "/index.html";

export function LandingPage() {
  function goHome() {
    window.location.replace(HOME_URL);
  }

  return (
    <main className="lp">
      <video
        className="lp__video"
        src="/assets/video/arecon-cinematic.mp4"
        autoPlay
        muted
        playsInline
        preload="auto"
        aria-label="ARECON.AI welcome film"
        onEnded={goHome}
        onError={goHome}
      />
      <div className="lp__shade" aria-hidden="true" />
      <a className="lp__btn" href={HOME_URL}>
        Explore
        <svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true">
          <path d="M10 4v11m0 0l-4.5-4.5M10 15l4.5-4.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </a>
    </main>
  );
}
