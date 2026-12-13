import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  formatScore,
  formatSessionDate,
  formatSessionDateTime,
} from "../utils/sessionFormat";
import "./SessionCharts.css";

/**
 * Custom tooltip showing the session date/time (Europe/Istanbul) and metric value.
 */
function SessionChartTooltip({ active, payload, unitLabel, formatValue }) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }

  const point = payload[0]?.payload;
  const rawValue = payload[0]?.value;
  if (!point) {
    return null;
  }

  return (
    <div className="session-chart-tooltip">
      <div className="session-chart-tooltip-time">{point.dateTimeLabel}</div>
      <div className="session-chart-tooltip-val">
        {unitLabel}: {formatValue(rawValue)}
      </div>
    </div>
  );
}

/**
 * Displays two responsive line charts ("Score over time" and "Peak force over time")
 * sorted chronologically (ascending) from a copy of the filtered sessions array.
 * Returns null when there are no sessions to plot.
 * @param {{ sessions: Array }} props
 */
export default function SessionCharts({ sessions }) {
  const [isNarrow, setIsNarrow] = useState(() =>
    typeof window !== "undefined" ? window.innerWidth <= 520 : false
  );

  useEffect(() => {
    if (typeof window === "undefined" || !window.matchMedia) {
      return undefined;
    }
    const media = window.matchMedia("(max-width: 520px)");
    const onChange = (event) => setIsNarrow(event.matches);
    setIsNarrow(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  const chartData = useMemo(() => {
    if (!Array.isArray(sessions) || sessions.length === 0) {
      return [];
    }

    // Sort a copy ascending by date_time so the table's newest-first order is untouched.
    const sorted = [...sessions].sort(
      (a, b) => new Date(a.date_time).getTime() - new Date(b.date_time).getTime()
    );

    return sorted.map((session, index) => {
      const clampedForce = Math.min(
        1,
        Math.max(0, Number(session.peak_force ?? 0))
      );
      return {
        xKey: String(index),
        dateLabel: formatSessionDate(session.date_time),
        dateTimeLabel: formatSessionDateTime(session.date_time),
        score: Number(session.score ?? 0),
        peakForcePct: Number((clampedForce * 100).toFixed(1)),
      };
    });
  }, [sessions]);

  const pointByKey = useMemo(() => {
    const map = {};
    for (const point of chartData) {
      map[point.xKey] = point;
    }
    return map;
  }, [chartData]);

  // Always label the first and last session, plus up to 3 evenly spaced middle ticks
  // (up to 1 middle tick on narrow 375px screens), skipping duplicate consecutive dates.
  const tickKeys = useMemo(() => {
    const n = chartData.length;
    if (n === 0) return [];
    if (n === 1) return [chartData[0].xKey];
    if (n === 2) return [chartData[0].xKey, chartData[1].xKey];

    const maxMiddle = isNarrow ? 1 : 3;
    const totalSlots = maxMiddle + 2;
    const lastLabel = chartData[n - 1].dateLabel;

    const chosen = [chartData[0].xKey];
    let prevLabel = chartData[0].dateLabel;
    let prevIndex = 0;

    for (let k = 1; k <= maxMiddle; k += 1) {
      const idx = Math.round((k * (n - 1)) / (totalSlots - 1));
      if (idx <= prevIndex || idx >= n - 1) {
        continue;
      }
      const label = chartData[idx].dateLabel;
      if (label === prevLabel || label === lastLabel) {
        continue;
      }
      chosen.push(chartData[idx].xKey);
      prevLabel = label;
      prevIndex = idx;
    }

    chosen.push(chartData[n - 1].xKey);
    return chosen;
  }, [chartData, isNarrow]);

  if (chartData.length === 0) {
    return null;
  }

  const sessionNoun = chartData.length === 1 ? "session" : "sessions";

  return (
    <div className="session-charts-grid">
      <div
        className="session-chart-card"
        role="img"
        aria-label={`Line chart of score over time, ${chartData.length} ${sessionNoun}`}
      >
        <h3 className="session-chart-title">Score over time</h3>
        <div className="session-chart-body">
          <ResponsiveContainer width="100%" height={260}>
            <LineChart
              data={chartData}
              margin={{ top: 10, right: 32, left: 16, bottom: 26 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e5" />
              <XAxis
                dataKey="xKey"
                type="category"
                ticks={tickKeys}
                interval={0}
                padding={{ left: 16, right: 20 }}
                tickFormatter={(key) => pointByKey[key]?.dateLabel || ""}
                tick={{ fontSize: 11, fill: "#444444" }}
                label={{
                  value: "Date (Europe/Istanbul)",
                  position: "insideBottom",
                  offset: -16,
                  fontSize: 12,
                  fill: "#444444",
                }}
              />
              <YAxis
                tick={{ fontSize: 12, fill: "#444444" }}
                label={{
                  value: "Score (points)",
                  angle: -90,
                  position: "insideLeft",
                  fontSize: 12,
                  fill: "#444444",
                }}
              />
              <Tooltip
                content={
                  <SessionChartTooltip
                    unitLabel="Score"
                    formatValue={(val) => formatScore(val)}
                  />
                }
              />
              <Line
                type="monotone"
                dataKey="score"
                stroke="#1a4f8a"
                strokeWidth={2}
                dot={{ r: 4, fill: "#1a4f8a" }}
                activeDot={{ r: 6 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div
        className="session-chart-card"
        role="img"
        aria-label={`Line chart of peak force over time, ${chartData.length} ${sessionNoun}`}
      >
        <h3 className="session-chart-title">Peak force over time</h3>
        <div className="session-chart-body">
          <ResponsiveContainer width="100%" height={260}>
            <LineChart
              data={chartData}
              margin={{ top: 10, right: 32, left: 16, bottom: 26 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e5e5e5" />
              <XAxis
                dataKey="xKey"
                type="category"
                ticks={tickKeys}
                interval={0}
                padding={{ left: 16, right: 20 }}
                tickFormatter={(key) => pointByKey[key]?.dateLabel || ""}
                tick={{ fontSize: 11, fill: "#444444" }}
                label={{
                  value: "Date (Europe/Istanbul)",
                  position: "insideBottom",
                  offset: -16,
                  fontSize: 12,
                  fill: "#444444",
                }}
              />
              <YAxis
                domain={[0, 100]}
                unit="%"
                tick={{ fontSize: 12, fill: "#444444" }}
                label={{
                  value: "Peak force (%)",
                  angle: -90,
                  position: "insideLeft",
                  fontSize: 12,
                  fill: "#444444",
                }}
              />
              <Tooltip
                content={
                  <SessionChartTooltip
                    unitLabel="Peak force"
                    formatValue={(val) => `${val}%`}
                  />
                }
              />
              <Line
                type="monotone"
                dataKey="peakForcePct"
                stroke="#1e6b3a"
                strokeWidth={2}
                dot={{ r: 4, fill: "#1e6b3a" }}
                activeDot={{ r: 6 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
