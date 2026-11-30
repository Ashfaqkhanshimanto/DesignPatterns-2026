import type { ReadingDto } from "../../services/api";

type ReadingChartProps = {
  readings: ReadingDto[];
  unit?: string;
  height?: number;
  emptyMessage?: string;
};

const WIDTH = 640;
const PADDING_X = 24;
const PADDING_Y = 28;

function formatValue(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(2);
}

export default function ReadingChart({
  readings,
  unit,
  height = 200,
  emptyMessage = "No readings in this range.",
}: ReadingChartProps) {
  const sorted = [...readings].sort(
    (left, right) =>
      Date.parse(left.recorded_at) - Date.parse(right.recorded_at),
  );

  if (sorted.length === 0) {
    return (
      <div className="flex h-48 items-center justify-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 text-center text-sm text-slate-500">
        {emptyMessage}
      </div>
    );
  }

  const values = sorted.map((reading) => reading.value);
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const span = maximum - minimum || 1;
  const chartHeight = height - PADDING_Y * 2;
  const chartWidth = WIDTH - PADDING_X * 2;

  const pointFor = (reading: ReadingDto, index: number) => {
    const x =
      PADDING_X +
      (sorted.length === 1
        ? chartWidth / 2
        : (index / (sorted.length - 1)) * chartWidth);
    const y =
      PADDING_Y +
      (1 - (reading.value - minimum) / span) * chartHeight;

    return { x, y };
  };

  const points = sorted.map(pointFor);
  const linePath = points
    .map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`)
    .join(" ");
  const areaPath = [
    `M ${points[0].x} ${PADDING_Y + chartHeight}`,
    ...points.map((point) => `L ${point.x} ${point.y}`),
    `L ${points[points.length - 1].x} ${PADDING_Y + chartHeight}`,
    "Z",
  ].join(" ");

  const chartUnit = unit ?? sorted[0]?.unit ?? "";
  const startLabel = new Date(sorted[0].recorded_at).toLocaleString();
  const endLabel = new Date(
    sorted[sorted.length - 1].recorded_at,
  ).toLocaleString();

  return (
    <div className="space-y-2">
      <svg
        role="img"
        aria-label={`Readings chart, ${formatValue(minimum)} to ${formatValue(
          maximum,
        )} ${chartUnit}`}
        viewBox={`0 0 ${WIDTH} ${height}`}
        className="h-auto w-full"
      >
        {[0, 0.25, 0.5, 0.75, 1].map((ratio) => {
          const y = PADDING_Y + ratio * chartHeight;

          return (
            <line
              key={ratio}
              x1={PADDING_X}
              x2={WIDTH - PADDING_X}
              y1={y}
              y2={y}
              stroke="#e2e8f0"
              strokeWidth="1"
            />
          );
        })}

        <path d={areaPath} fill="var(--color-ok-soft)" opacity="0.7" />
        <path
          d={linePath}
          fill="none"
          stroke="var(--color-ok)"
          strokeWidth="2.5"
          strokeLinejoin="round"
          strokeLinecap="round"
        />

        {sorted.length <= 40 &&
          points.map((point, index) => (
            <circle
              key={`${sorted[index].recorded_at}-${index}`}
              cx={point.x}
              cy={point.y}
              r="3"
              fill="white"
              stroke="var(--color-ok)"
              strokeWidth="2"
            />
          ))}

        <text
          x={PADDING_X}
          y={16}
          fill="#64748b"
          fontSize="12"
          fontWeight="600"
        >
          {formatValue(maximum)} {chartUnit}
        </text>

        <text
          x={PADDING_X}
          y={height - 6}
          fill="#64748b"
          fontSize="12"
        >
          {formatValue(minimum)} {chartUnit}
        </text>
      </svg>

      <div className="flex flex-wrap justify-between gap-2 text-xs text-slate-500">
        <span>{startLabel}</span>
        <span>{endLabel}</span>
      </div>
    </div>
  );
}
