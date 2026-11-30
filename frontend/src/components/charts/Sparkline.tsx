import type { ReadingDto } from "../../services/api";

export default function Sparkline({
  readings,
}: {
  readings: ReadingDto[];
}) {
  const values = [...readings]
    .sort(
      (left, right) =>
        Date.parse(left.recorded_at) - Date.parse(right.recorded_at),
    )
    .map((reading) => reading.value);

  if (values.length < 2) {
    return (
      <span className="text-xs text-slate-400">
        No trend yet
      </span>
    );
  }

  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const span = maximum - minimum || 1;
  const points = values
    .map((value, index) => {
      const x = (index / (values.length - 1)) * 100;
      const y = 28 - ((value - minimum) / span) * 24;

      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 100 32"
      className="h-8 w-full"
      preserveAspectRatio="none"
    >
      <polyline
        points={points}
        fill="none"
        stroke="var(--color-ok)"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        vectorEffect="non-scaling-stroke"
      />
    </svg>
  );
}
