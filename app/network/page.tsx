"use client";

import { useEffect, useState, useCallback } from "react";
import {
  Search,
  RefreshCw,
  AlertTriangle,
  Cpu,
  CircleDot,
  Info,
} from "lucide-react";
import { PageHeader, Stat } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { NetworkGraphCanvas, NodeData, EdgeData } from "@/components/graph/NetworkGraphCanvas";
import { apiFetch, getApiUrl } from "@/lib/api";
import { cn, formatAmount } from "@/lib/utils";

interface GraphStats {
  total_accounts: number;
  total_transactions: number;
  total_cycles_detected: number;
  total_connected_clusters: number;
  largest_cluster_size: number;
  top_hub_accounts: Array<{
    account_id: string;
    degree: number;
    in_degree: number;
    out_degree: number;
    highest_decision: string;
    risk_score: number;
  }>;
  sample_cycles: string[][];
}

interface NodeFeatures {
  in_degree: number;
  out_degree: number;
  total_in: number;
  total_out: number;
  tx_count: number;
  flow_ratio: number;
  is_in_cycle: boolean;
  neighbor_fraud_count: number;
  graph_risk_boost: number;
  reason_codes: Array<{ code: string; description: string }>;
}

export default function NetworkGraphPage() {
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [nodes, setNodes] = useState<NodeData[]>([]);
  const [edges, setEdges] = useState<EdgeData[]>([]);
  const [selectedNode, setSelectedNode] = useState<NodeData | null>(null);
  const [nodeFeatures, setNodeFeatures] = useState<NodeFeatures | null>(null);

  const [searchAccount, setSearchAccount] = useState("");
  const [depth, setDepth] = useState(2);
  const [limit, setLimit] = useState(60);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Fetch Graph Stats & Subgraph
  const loadGraph = useCallback(async (accountId?: string) => {
    setError(null);
    try {
      const controller = new AbortController();
      const baseUrl = await getApiUrl(controller.signal);

      // Load Stats
      const statsRes = await apiFetch(`${baseUrl}/api/graph/stats`);
      if (statsRes.ok) {
        const statsData = await statsRes.json();
        setStats(statsData);
      }

      // Load Subgraph
      const query = new URLSearchParams({
        depth: String(depth),
        limit: String(limit),
      });
      if (accountId) query.set("account_id", accountId);

      const subRes = await apiFetch(`${baseUrl}/api/graph/subgraph?${query.toString()}`);
      if (subRes.ok) {
        const subData = await subRes.json();
        setNodes(subData.nodes || []);
        setEdges(subData.edges || []);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Không thể tải dữ liệu đồ thị");
    }
  }, [depth, limit]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      if (!cancelled) {
        await loadGraph();
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadGraph]);

  // Load detailed node features when selected
  useEffect(() => {
    if (!selectedNode) {
      return;
    }

    let active = true;
    (async () => {
      try {
        const controller = new AbortController();
        const baseUrl = await getApiUrl(controller.signal);
        const res = await apiFetch(`${baseUrl}/api/graph/accounts/${encodeURIComponent(selectedNode.id)}/features`);
        if (res.ok && active) {
          const data = await res.json();
          setNodeFeatures(data);
        }
      } catch {
        // keep fallback
      }
    })();

    return () => {
      active = false;
    };
  }, [selectedNode]);

  // Trigger Graph Sync
  const handleSync = async () => {
    setSyncing(true);
    try {
      const controller = new AbortController();
      const baseUrl = await getApiUrl(controller.signal);
      await apiFetch(`${baseUrl}/api/graph/sync`, { method: "POST" });
      await loadGraph(searchAccount || undefined);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Lỗi đồng bộ đồ thị");
    } finally {
      setSyncing(false);
    }
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadGraph(searchAccount.trim() || undefined);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Đồ thị mạng lưới giao dịch (Mô phỏng)"
        description="Trực quan hóa đồ thị mô phỏng từ hash transaction_id và các vòng C_RING_* cấy sẵn để minh họa thuật toán phát hiện chu trình. Chỉ phục vụ tham khảo, không ảnh hưởng risk_score hay quyết định giao dịch."
        actions={
          <button
            onClick={handleSync}
            disabled={syncing}
            className="flex items-center gap-1.5 rounded-lg border border-border-default bg-bg-surface px-3 py-1.5 text-xs font-medium text-text-secondary transition-colors hover:bg-bg-hover hover:text-text-primary disabled:opacity-50"
          >
            <RefreshCw className={cn("size-3.5", syncing && "animate-spin")} />
            {syncing ? "Đang phân tích lại..." : "Đồng bộ từ Database"}
          </button>
        }
        meta={
          <>
            <Stat label="Tài khoản trong mạng" value={stats?.total_accounts ?? nodes.length} />
            <Stat label="Giao dịch kết nối" value={stats?.total_transactions ?? edges.length} />
            <Stat
              label="Chu trình rửa tiền"
              value={stats?.total_cycles_detected ?? 0}
              tone={(stats?.total_cycles_detected ?? 0) > 0 ? "danger" : "default"}
            />
            <Stat label="Cụm liên thông" value={stats?.total_connected_clusters ?? 1} />
          </>
        }
      />

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-950/30 px-3.5 py-2 text-xs text-red-300">
          {error}
        </div>
      )}

      <div className="rounded-lg border border-sky-500/30 bg-sky-950/30 px-3.5 py-2.5 text-xs text-sky-200 flex items-start gap-2.5">
        <Info className="size-4 text-sky-400 shrink-0 mt-0.5" />
        <div>
          <span className="font-semibold text-sky-300">Đồ thị mô phỏng (vòng cấy sẵn để minh họa thuật toán):</span>{" "}
          Tài khoản được sinh từ hash của <code className="font-mono text-sky-100">transaction_id</code> và các vòng{" "}
          <code className="font-mono text-sky-100">C_RING_0..3</code> là vòng mẫu tự cấy. Chỉ số đồ thị{" "}
          <span className="font-semibold">chỉ mang tính tham khảo, không ảnh hưởng điểm rủi ro hay quyết định giao dịch</span>.
        </div>
      </div>

      {/* Filter and Search Bar */}
      <Card className="p-3">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <form onSubmit={handleSearchSubmit} className="flex flex-1 items-center gap-2">
            <div className="relative flex-1 max-w-md">
              <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-text-muted" />
              <input
                type="text"
                placeholder="Nhập Account ID (ví dụ: C_RING_0_A hoặc C1000000001)..."
                value={searchAccount}
                onChange={(e) => setSearchAccount(e.target.value)}
                className="w-full rounded-lg border border-border-default bg-bg-base py-1.5 pl-9 pr-3 text-xs text-text-primary placeholder:text-text-muted focus:border-primary focus:outline-none focus:ring-1 focus:ring-primary"
              />
            </div>
            <button
              type="submit"
              className="rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-white transition-opacity hover:opacity-90"
            >
              Truy vấn đồ thị con
            </button>
            {searchAccount && (
              <button
                type="button"
                onClick={() => {
                  setSearchAccount("");
                  loadGraph();
                }}
                className="text-xs text-text-muted hover:text-text-primary"
              >
                Xóa lọc
              </button>
            )}
          </form>

          <div className="flex items-center gap-3 text-xs text-text-muted">
            <label className="flex items-center gap-1.5">
              <span>Độ sâu (Bán kính):</span>
              <select
                value={depth}
                onChange={(e) => setDepth(Number(e.target.value))}
                className="rounded border border-border-default bg-bg-base px-2 py-1 text-text-primary"
              >
                <option value={1}>1-hop (Liền kề)</option>
                <option value={2}>2-hops (Khuyên dùng)</option>
                <option value={3}>3-hops (Rộng)</option>
              </select>
            </label>

            <label className="flex items-center gap-1.5">
              <span>Giới hạn nút:</span>
              <select
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="rounded border border-border-default bg-bg-base px-2 py-1 text-text-primary"
              >
                <option value={30}>30 nút</option>
                <option value={60}>60 nút</option>
                <option value={100}>100 nút</option>
              </select>
            </label>
          </div>
        </div>
      </Card>

      {/* Main Content Grid: Left Graph Canvas, Right Inspector */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12 min-h-[620px]">
        {/* Canvas Visualizer */}
        <div className="lg:col-span-8 flex flex-col h-[620px]">
          <NetworkGraphCanvas
            nodes={nodes}
            edges={edges}
            onSelectNode={(n) => {
              setSelectedNode(n);
              if (!n) setNodeFeatures(null);
            }}
            selectedNodeId={selectedNode?.id}
            className="flex-1 shadow-md"
          />
        </div>

        {/* Inspector Panel */}
        <div className="lg:col-span-4 flex flex-col gap-4">
          <Card className="flex-1 p-4 flex flex-col overflow-y-auto max-h-[620px]">
            {selectedNode ? (
              <div className="space-y-4">
                <div className="flex items-start justify-between border-b border-border-default pb-3">
                  <div>
                    <span className="text-[10px] font-semibold uppercase tracking-wider text-text-muted">
                      Chi tiết tài khoản (Node)
                    </span>
                    <h3 className="font-mono text-base font-bold text-text-primary">{selectedNode.id}</h3>
                  </div>
                  <span
                    className={cn(
                      "rounded-full px-2 py-0.5 text-[11px] font-semibold",
                      selectedNode.highest_decision === "BLOCK_SIMULATED" && "bg-red-500/20 text-red-400 border border-red-500/30",
                      selectedNode.highest_decision === "REVIEW" && "bg-amber-500/20 text-amber-400 border border-amber-500/30",
                      selectedNode.highest_decision === "APPROVE" && "bg-sky-500/20 text-sky-400 border border-sky-500/30"
                    )}
                  >
                    {selectedNode.highest_decision}
                  </span>
                </div>

                {/* Laundering Cycle Banner if node is in cycle */}
                {selectedNode.is_in_cycle && (
                  <div className="rounded-lg bg-purple-950/40 p-3 border border-purple-500/40 text-xs text-purple-200 flex items-start gap-2.5">
                    <AlertTriangle className="size-4 text-purple-400 shrink-0 mt-0.5" />
                    <div>
                      <div className="font-semibold text-purple-300">Phát hiện chu trình luân chuyển tiền!</div>
                      <div className="mt-0.5 text-[11px] text-purple-200/80 leading-relaxed">
                        Thuật toán DFS phát hiện tài khoản này tham gia vòng tròn luân chuyển tiền khép kín (A → B → C → A).
                      </div>
                    </div>
                  </div>
                )}

                {/* Graph Topology Metrics */}
                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-bg-base p-2.5 border border-border-default">
                    <span className="text-[10px] text-text-muted">Bậc vào (In-Degree)</span>
                    <div className="text-sm font-semibold text-text-primary">{selectedNode.in_degree} người gửi</div>
                  </div>
                  <div className="rounded-lg bg-bg-base p-2.5 border border-border-default">
                    <span className="text-[10px] text-text-muted">Bậc ra (Out-Degree)</span>
                    <div className="text-sm font-semibold text-text-primary">{selectedNode.out_degree} người nhận</div>
                  </div>
                  <div className="rounded-lg bg-bg-base p-2.5 border border-border-default">
                    <span className="text-[10px] text-text-muted">Tổng nhận (Inflow)</span>
                    <div className="text-xs font-semibold text-emerald-400">{formatAmount(selectedNode.total_in)}</div>
                  </div>
                  <div className="rounded-lg bg-bg-base p-2.5 border border-border-default">
                    <span className="text-[10px] text-text-muted">Tổng gửi (Outflow)</span>
                    <div className="text-xs font-semibold text-rose-400">{formatAmount(selectedNode.total_out)}</div>
                  </div>
                </div>

                {/* AI Graph Risk Ranking Factors */}
                {nodeFeatures && (
                  <div className="space-y-2 border-t border-border-default pt-3">
                    <div className="flex items-center justify-between">
                      <span className="flex items-center gap-1.5 text-xs font-semibold text-text-primary">
                        <Cpu className="size-3.5 text-primary" />
                        Đặc trưng đồ thị (AI Risk Ranking)
                      </span>
                      {nodeFeatures.graph_risk_boost > 0 && (
                        <span
                          title="Chỉ tham khảo, không cộng vào risk_score thật và không đổi quyết định"
                          className="font-mono text-[11px] font-bold text-amber-400"
                        >
                          +{nodeFeatures.graph_risk_boost} pts (tham khảo)
                        </span>
                      )}
                    </div>

                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between text-xs text-text-secondary">
                        <span>Tỷ lệ dòng tiền (In/Out):</span>
                        <span className="font-mono">{nodeFeatures.flow_ratio}</span>
                      </div>
                      <div className="flex items-center justify-between text-xs text-text-secondary">
                        <span>Liên kết tài khoản rủi ro:</span>
                        <span className="font-mono">{nodeFeatures.neighbor_fraud_count} tài khoản</span>
                      </div>
                    </div>

                    {nodeFeatures.reason_codes.length > 0 && (
                      <div className="mt-2 space-y-1">
                        <span className="text-[10px] font-semibold text-text-muted uppercase">Lý do tăng rủi ro:</span>
                        {nodeFeatures.reason_codes.map((rc, idx) => (
                          <div key={idx} className="rounded bg-bg-base px-2.5 py-1.5 text-[11px] text-text-secondary border border-border-default">
                            <span className="font-mono font-semibold text-primary">{rc.code}: </span>
                            {rc.description}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            ) : (
              <div className="flex flex-1 flex-col items-center justify-center text-center p-4">
                <CircleDot className="size-10 text-text-muted/40 mb-3" />
                <h4 className="text-xs font-semibold text-text-primary">Chọn một tài khoản hoặc giao dịch</h4>
                <p className="mt-1 text-[11px] text-text-muted leading-relaxed max-w-[220px]">
                  Nhấp vào một đỉnh (Node) trên đồ thị Canvas để xem phân tích mạng lưới, bậc giao dịch và cảnh báo chu trình rửa tiền.
                </p>

                {/* Top detected cycles quick list */}
                {stats && stats.sample_cycles.length > 0 && (
                  <div className="mt-6 w-full text-left space-y-2 border-t border-border-default pt-4">
                    <span className="text-[11px] font-semibold text-purple-400 flex items-center gap-1.5">
                      <AlertTriangle className="size-3.5" />
                      Chu trình rửa tiền mẫu:
                    </span>
                    {stats.sample_cycles.map((cyc, idx) => (
                      <button
                        key={idx}
                        onClick={() => {
                          setSearchAccount(cyc[0]);
                          loadGraph(cyc[0]);
                        }}
                        className="w-full text-left rounded-lg bg-bg-base p-2 border border-border-default hover:border-purple-500/50 text-[11px] font-mono text-text-secondary transition-colors"
                      >
                        {cyc.join(" → ")} → {cyc[0]}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
