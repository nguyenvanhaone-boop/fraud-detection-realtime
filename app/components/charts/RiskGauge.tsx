"use client";

import { riskHex } from "@/lib/utils";

interface RiskGaugeProps {
  score: number;
  size?: number;
  label?: string;
}

export function RiskGauge({ score, size = 180, label = "Điểm rủi ro" }: RiskGaugeProps) {
  const radius = (size - 40) / 2;
  const strokeWidth = 16;
  const circumference = 2 * Math.PI * radius;
  const progress = (score / 100) * circumference;
  const color = riskHex(score);

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="transform -rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--border-subtle)"
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={circumference - progress}
          strokeLinecap="round"
          style={{
            transition: "stroke-dashoffset 0.6s cubic-bezier(0.16, 1, 0.3, 1)",
            filter: `drop-shadow(0 0 6px ${color}40)`,
          }}
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-bold tabular-nums font-mono" style={{ color }}>
          {score}
        </span>
        <span className="text-[11px] text-text-muted mt-0.5">{label}</span>
      </div>
    </div>
  );
}
