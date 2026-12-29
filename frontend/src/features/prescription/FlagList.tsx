import type { Flag } from "../../shared/types";

export type FlagState = { flag: Flag; key: string; confirmed: boolean };

type Props = { flags: FlagState[]; onConfirm: (key: string) => void };

export default function FlagList({ flags, onConfirm }: Props) {
  if (flags.length === 0) return null;
  return (
    <ul className="flags">
      {flags.map(({ flag, key, confirmed }) => (
        <li key={key} className={`flag ${confirmed ? "done" : flag.level}`}>
          <span>{flag.message}</span>
          {flag.level === "red" &&
            (confirmed ? (
              <em>You confirmed this</em>
            ) : (
              // A medicine without a name cannot be confirmed, only filled in or removed.
              flag.field !== "name" && (
                <button type="button" onClick={() => onConfirm(key)}>
                  Keep as is
                </button>
              )
            ))}
        </li>
      ))}
    </ul>
  );
}
