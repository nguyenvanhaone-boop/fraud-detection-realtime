"use client";

import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import { riskHex } from "@/lib/utils";

interface DataPoint {
  bin: string;
  count: number;
  isFraud: boolean;
}

export function RiskHistogram({ data }: { data: DataPoint[] }) {
  return (
    <div className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 8, left: -8, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
          <XAxis
            dataKey="bin"
            stroke="var(--text-muted)"
            fontSize={11}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            stroke="var(--text-muted)"
            fontSize={11}
            tickLine={false}
            axisLine={false}
            width={50}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--bg-surface)",
              border: "1px solid var(--border-default)",
              borderRadius: "8px",
              fontSize: "12px",
              boxShadow: "var(--shadow-md)",
            }}
            cursor={{ fill: "var(--bg-hover)", opacity: 0.6 }}
          />
          <Bar dataKey="count" radius={[4, 4, 0, 0]}>
            {data.map((entry, index) => {
              const binStart = parseInt(entry.bin.split("-")[0]);
              return (
                <Cell
                  key={`cell-${index}`}
                  fill={riskHex(binStart)}
                  opacity={0.85}
                />
              );
            })}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
