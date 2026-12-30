// Small line icons, so the app needs no icon library.
const PATHS = {
  pulse: "M2 14h4l3-9 5 15 3-9 2 3h3",
  mic: "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3M8 21h8",
  stop: "M7 7h10v10H7z",
  pill: "M10.5 20.5a4.9 4.9 0 0 1-7-7l10-10a4.9 4.9 0 0 1 7 7zM8.5 8.5l7 7",
  notes: "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7",
  help: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7M12 17h.01",
  star: "M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1-5.4-2.9-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z",
  userPlus: "M10 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM3 21a7 7 0 0 1 14 0M19 8v6M16 11h6",
  calendar: "M5 5h14v15H5zM5 10h14M9 3v4M15 3v4",
  clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2",
  chat: "M12 4c5 0 9 3 9 7.5S17 19 12 19c-1 0-2-.1-3-.4L4 20l1.3-3.5C3.9 15.2 3 13.5 3 11.500 3 7 7 4 12 4z",
  heart: "M12 20S3 14.5 3 8.8A4.8 4.8 0 0 1 12 6.5a4.8 4.8 0 0 1 9 2.3C21 14.500 12 20 12 20z",
  steth: "M5 3v6a5 5 0 0 0 10 0V3M10 14v2a5 5 0 0 0 10 0v-2M20 10a2 2 0 1 0 0 4 2 2 0 0 0 0-4z",
  asterisk: "M12 4v16M5 8l14 8M19 8L5 16",
  flask: "M9 3h6M10 3v6l-5 9a2 2 0 0 0 1.8 3h10.400a2 2 0 0 0 1.8-3l-5-9V3M8 15h8",
  list: "M5 4h14v16H5zM9 9h6M9 13h6M9 17h4",
  sparkle: "M11 4l2 6 6 2-6 2-2 6-2-6-6-2 6-2zM19 3v4M17 5h4",
  warn: "M12 4L2.500 20h19zM12 10v4M12 17h.01",
  edit: "M4 20l1-4L16 5l3 3L8 19zM14 7l3 3",
  print: "M7 9V4h10v5M7 18H4v-8h16v8h-3M7 15h10v6H7z",
  plus: "M12 5v14M5 12h14",
  play: "M8 5l11 7-11 7z",
};

export type IconName = keyof typeof PATHS;

export default function Icon({ name }: { name: IconName }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  );
}
