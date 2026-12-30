type Props = { words: string[]; unused: number[]; play?: (at: number[]) => void };

export default function Transcript({ words, unused, play }: Props) {
  const skipped = new Set(unused);
  return (
    <section className="heard-box">
      <h2>Heard</h2>
      <p className="heard">
        {words.map((word, index) => (
          <span key={index}>
            <span
              className={[skipped.has(index) && "unused", play && "playable"].filter(Boolean).join(" ")}
              onClick={play && (() => play([index, index]))}
            >
              {word}
            </span>{" "}
          </span>
        ))}
      </p>
      {play && <p className="hint">Tap a word to hear it.</p>}
      {unused.length > 0 && <p className="hint">Underlined words were not used in the draft.</p>}
    </section>
  );
}
