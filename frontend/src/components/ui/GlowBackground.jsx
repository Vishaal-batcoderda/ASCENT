function GlowBackground() {
  return (
    <div
      className="fixed inset-0 -z-50"
      style={{
        backgroundColor: "var(--bg)",
        backgroundImage: `
          radial-gradient(circle at top left,
            rgba(46,111,87,0.05),
            transparent 35%),

          radial-gradient(circle at bottom right,
            rgba(166,124,82,0.04),
            transparent 35%)
        `
      }}
    />
  );
}

export default GlowBackground;