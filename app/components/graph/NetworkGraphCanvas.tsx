"use client";

import React, { useEffect, useRef, useState, useCallback } from "react";
import { ZoomIn, ZoomOut, RotateCcw, Play, Pause, Search, RefreshCw, AlertTriangle, ShieldCheck, Layers } from "lucide-react";

export interface NodeData {
  id: string;
  label: string;
  node_type: string;
  risk_score: number;
  highest_decision: string;
  tx_count: number;
  total_in: number;
  total_out: number;
  in_degree: number;
  out_degree: number;
  is_in_cycle: boolean;
  x?: number;
  y?: number;
  vx?: number;
  vy?: number;
  radius?: number;
}

export interface EdgeData {
  source: string;
  target: string;
  transaction_id: string;
  amount: number;
  type: string;
  step: number;
  decision: string;
  risk_score: number;
  is_cycle_edge: boolean;
}

interface NetworkGraphCanvasProps {
  nodes: NodeData[];
  edges: EdgeData[];
  onSelectNode?: (node: NodeData | null) => void;
  onSelectEdge?: (edge: EdgeData | null) => void;
  selectedNodeId?: string | null;
  filterDecision?: string;
  className?: string;
}

export function NetworkGraphCanvas({
  nodes: initialNodes,
  edges,
  onSelectNode,
  onSelectEdge,
  selectedNodeId,
  filterDecision = "ALL",
  className = "",
}: NetworkGraphCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  // Simulation state
  const [nodes, setNodes] = useState<NodeData[]>([]);
  const nodesRef = useRef<NodeData[]>([]);
  const [isRunning, setIsRunning] = useState(true);

  // Viewport / Camera state
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [zoom, setZoom] = useState(1);
  const panRef = useRef({ x: 0, y: 0 });
  const zoomRef = useRef(1);

  // Interaction state
  const isDraggingRef = useRef(false);
  const dragNodeRef = useRef<NodeData | null>(null);
  const dragStartRef = useRef({ x: 0, y: 0 });
  const hoveredNodeRef = useRef<NodeData | null>(null);
  const [hoveredNode, setHoveredNode] = useState<NodeData | null>(null);
  const [mousePos, setMousePos] = useState({ x: 0, y: 0 });

  // Filter search
  const [searchTerm, setSearchTerm] = useState("");

  // Sync refs
  useEffect(() => {
    panRef.current = pan;
  }, [pan]);
  useEffect(() => {
    zoomRef.current = zoom;
  }, [zoom]);

  // Initialize or update node positions
  useEffect(() => {
    const width = containerRef.current?.clientWidth || 800;
    const height = containerRef.current?.clientHeight || 600;

    const existingMap = new Map(nodesRef.current.map((n) => [n.id, n]));
    const initialized: NodeData[] = initialNodes.map((n, i) => {
      const existing = existingMap.get(n.id);
      if (existing && existing.x !== undefined && existing.y !== undefined) {
        return { ...n, x: existing.x, y: existing.y, vx: 0, vy: 0 };
      }
      // Circular initial distribution around center
      const angle = (i / Math.max(initialNodes.length, 1)) * 2 * Math.PI;
      const radius = 100 + (i % 4) * 60;
      return {
        ...n,
        x: width / 2 + Math.cos(angle) * radius,
        y: height / 2 + Math.sin(angle) * radius,
        vx: 0,
        vy: 0,
        radius: Math.max(14, Math.min(26, 12 + (n.in_degree + n.out_degree) * 2)),
      };
    });

    nodesRef.current = initialized;
    setNodes(initialized);
  }, [initialNodes]);

  // Color mapper based on risk & decision
  const getNodeColor = useCallback((node: NodeData) => {
    if (node.is_in_cycle) return { fill: "#7e22ce", stroke: "#c084fc", text: "#f3e8ff" }; // Purple for cycles
    if (node.highest_decision === "BLOCK_SIMULATED") return { fill: "#dc2626", stroke: "#fca5a5", text: "#fef2f2" }; // Red
    if (node.highest_decision === "REVIEW") return { fill: "#d97706", stroke: "#fde68a", text: "#fffbeb" }; // Amber
    return { fill: "#0284c7", stroke: "#7dd3fc", text: "#f0f9ff" }; // Sky Blue
  }, []);

  // Force-directed physics step
  const updatePhysics = useCallback(() => {
    const currentNodes = nodesRef.current;
    if (!currentNodes.length) return;

    const width = containerRef.current?.clientWidth || 800;
    const height = containerRef.current?.clientHeight || 600;
    const cx = width / 2;
    const cy = height / 2;

    const nodeMap = new Map(currentNodes.map((n) => [n.id, n]));

    // 1. Coulomb Repulsion between all pairs: F = k / d^2
    const kRepel = 2800;
    for (let i = 0; i < currentNodes.length; i++) {
      const n1 = currentNodes[i];
      for (let j = i + 1; j < currentNodes.length; j++) {
        const n2 = currentNodes[j];
        const dx = (n1.x || 0) - (n2.x || 0);
        const dy = (n1.y || 0) - (n2.y || 0);
        const distSq = dx * dx + dy * dy + 100;
        const dist = Math.sqrt(distSq);
        const force = kRepel / distSq;

        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;

        n1.vx = (n1.vx || 0) + fx;
        n1.vy = (n1.vy || 0) + fy;
        n2.vx = (n2.vx || 0) - fx;
        n2.vy = (n2.vy || 0) - fy;
      }
    }

    // 2. Hooke Spring Attraction along edges: F = k * (d - l0)
    const kSpring = 0.04;
    const restLength = 110;
    for (const edge of edges) {
      const src = nodeMap.get(edge.source);
      const tgt = nodeMap.get(edge.target);
      if (src && tgt && src !== tgt) {
        const dx = (tgt.x || 0) - (src.x || 0);
        const dy = (tgt.y || 0) - (src.y || 0);
        const dist = Math.sqrt(dx * dx + dy * dy) || 1;
        const force = (dist - restLength) * kSpring;

        const fx = (dx / dist) * force;
        const fy = (dy / dist) * force;

        src.vx = (src.vx || 0) + fx;
        src.vy = (src.vy || 0) + fy;
        tgt.vx = (tgt.vx || 0) - fx;
        tgt.vy = (tgt.vy || 0) - fy;
      }
    }

    // 3. Center gravity and integration with damping
    const damping = 0.82;
    const gravity = 0.02;

    for (const n of currentNodes) {
      if (n === dragNodeRef.current) continue; // pinned while dragging

      n.vx = (n.vx || 0) + (cx - (n.x || 0)) * gravity;
      n.vy = (n.vy || 0) + (cy - (n.y || 0)) * gravity;

      n.vx = (n.vx || 0) * damping;
      n.vy = (n.vy || 0) * damping;

      n.x = (n.x || 0) + (n.vx || 0);
      n.y = (n.y || 0) + (n.vy || 0);
    }
  }, [edges]);

  // Canvas render loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let animId: number;

    const render = () => {
      if (isRunning) {
        updatePhysics();
      }

      const rect = canvas.getBoundingClientRect();
      const dpr = window.devicePixelRatio || 1;

      if (canvas.width !== rect.width * dpr || canvas.height !== rect.height * dpr) {
        canvas.width = rect.width * dpr;
        canvas.height = rect.height * dpr;
      }

      ctx.save();
      ctx.scale(dpr, dpr);

      // Background
      ctx.fillStyle = "#090d16";
      ctx.fillRect(0, 0, rect.width, rect.height);

      // Draw subtle coordinate grid
      ctx.save();
      ctx.strokeStyle = "#162032";
      ctx.lineWidth = 1;
      const gridSize = 40 * zoomRef.current;
      const offsetX = (panRef.current.x * zoomRef.current) % gridSize;
      const offsetY = (panRef.current.y * zoomRef.current) % gridSize;
      for (let x = offsetX; x < rect.width; x += gridSize) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, rect.height);
        ctx.stroke();
      }
      for (let y = offsetY; y < rect.height; y += gridSize) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(rect.width, y);
        ctx.stroke();
      }
      ctx.restore();

      // World transformation
      ctx.save();
      ctx.translate(panRef.current.x, panRef.current.y);
      ctx.scale(zoomRef.current, zoomRef.current);

      const currentNodes = nodesRef.current;
      const nodeMap = new Map(currentNodes.map((n) => [n.id, n]));

      // 1. Draw Edges
      for (const edge of edges) {
        const src = nodeMap.get(edge.source);
        const tgt = nodeMap.get(edge.target);
        if (!src || !tgt || src.x === undefined || tgt.x === undefined) continue;

        const isCycle = edge.is_cycle_edge;
        const isHighRisk = edge.decision === "BLOCK_SIMULATED";

        ctx.beginPath();
        ctx.moveTo(src.x!, src.y!);
        ctx.lineTo(tgt.x!, tgt.y!);

        if (isCycle) {
          ctx.strokeStyle = "#c084fc"; // Purple highlight for cycle edges
          ctx.lineWidth = 2.5;
        } else if (isHighRisk) {
          ctx.strokeStyle = "#ef4444";
          ctx.lineWidth = 2;
        } else {
          ctx.strokeStyle = "rgba(71, 85, 105, 0.55)";
          ctx.lineWidth = 1.2;
        }
        ctx.stroke();

        // Draw Arrowhead pointing to target
        const dx = tgt.x! - src.x!;
        const dy = tgt.y! - src.y!;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist > 30) {
          const tgtRadius = tgt.radius || 18;
          const arrowX = tgt.x! - (dx / dist) * (tgtRadius + 4);
          const arrowY = tgt.y! - (dy / dist) * (tgtRadius + 4);
          const angle = Math.atan2(dy, dx);
          const arrowLength = 9;

          ctx.save();
          ctx.beginPath();
          ctx.fillStyle = isCycle ? "#c084fc" : isHighRisk ? "#ef4444" : "#64748b";
          ctx.moveTo(arrowX, arrowY);
          ctx.lineTo(
            arrowX - arrowLength * Math.cos(angle - Math.PI / 6),
            arrowY - arrowLength * Math.sin(angle - Math.PI / 6)
          );
          ctx.lineTo(
            arrowX - arrowLength * Math.cos(angle + Math.PI / 6),
            arrowY - arrowLength * Math.sin(angle + Math.PI / 6)
          );
          ctx.closePath();
          ctx.fill();
          ctx.restore();
        }
      }

      // 2. Draw Nodes
      for (const node of currentNodes) {
        if (node.x === undefined || node.y === undefined) continue;

        const radius = node.radius || 18;
        const isSelected = selectedNodeId === node.id;
        const isHovered = hoveredNodeRef.current?.id === node.id;
        const colors = getNodeColor(node);

        // Highlight ring if node is in cycle or selected
        if (node.is_in_cycle || isSelected) {
          ctx.beginPath();
          ctx.arc(node.x, node.y, radius + 5, 0, 2 * Math.PI);
          ctx.strokeStyle = node.is_in_cycle ? "#a855f7" : "#38bdf8";
          ctx.lineWidth = isSelected ? 3 : 2;
          ctx.stroke();
        }

        // Main Node Body
        ctx.beginPath();
        ctx.arc(node.x, node.y, radius, 0, 2 * Math.PI);
        ctx.fillStyle = colors.fill;
        ctx.fill();
        ctx.lineWidth = isHovered ? 2.5 : 1.5;
        ctx.strokeStyle = isHovered ? "#ffffff" : colors.stroke;
        ctx.stroke();

        // Node Label (Shortened ID)
        ctx.fillStyle = "#f8fafc";
        ctx.font = "bold 10px monospace";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        const label = node.id.length > 9 ? `${node.id.slice(0, 4)}..${node.id.slice(-3)}` : node.id;
        ctx.fillText(label, node.x, node.y);

        // Risk Badge indicator for high risk
        if (node.highest_decision === "BLOCK_SIMULATED" || node.is_in_cycle) {
          ctx.beginPath();
          ctx.arc(node.x + radius * 0.7, node.y - radius * 0.7, 5, 0, 2 * Math.PI);
          ctx.fillStyle = node.is_in_cycle ? "#c084fc" : "#ef4444";
          ctx.fill();
          ctx.strokeStyle = "#ffffff";
          ctx.lineWidth = 1;
          ctx.stroke();
        }
      }

      ctx.restore();
      ctx.restore();

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [isRunning, edges, getNodeColor, selectedNodeId, updatePhysics]);

  // Coordinate transformation helpers
  const screenToWorld = useCallback((screenX: number, screenY: number) => {
    return {
      x: (screenX - panRef.current.x) / zoomRef.current,
      y: (screenY - panRef.current.y) / zoomRef.current,
    };
  }, []);

  const findNodeAt = useCallback(
    (screenX: number, screenY: number): NodeData | null => {
      const world = screenToWorld(screenX, screenY);
      for (const n of nodesRef.current) {
        if (n.x === undefined || n.y === undefined) continue;
        const dx = world.x - n.x;
        const dy = world.y - n.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist <= (n.radius || 18) + 4) {
          return n;
        }
      }
      return null;
    },
    [screenToWorld]
  );

  // Mouse Handlers
  const handleMouseDown = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const hitNode = findNodeAt(x, y);
    if (hitNode) {
      dragNodeRef.current = hitNode;
      isDraggingRef.current = true;
      dragStartRef.current = { x: hitNode.x || 0, y: hitNode.y || 0 };
    } else {
      isDraggingRef.current = true;
      dragStartRef.current = { x: x - pan.x, y: y - pan.y };
    }
  };

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    setMousePos({ x: e.clientX, y: e.clientY });

    if (isDraggingRef.current) {
      if (dragNodeRef.current) {
        const world = screenToWorld(x, y);
        dragNodeRef.current.x = world.x;
        dragNodeRef.current.y = world.y;
        dragNodeRef.current.vx = 0;
        dragNodeRef.current.vy = 0;
      } else {
        setPan({
          x: x - dragStartRef.current.x,
          y: y - dragStartRef.current.y,
        });
      }
    } else {
      const hit = findNodeAt(x, y);
      hoveredNodeRef.current = hit;
      setHoveredNode(hit);
    }
  };

  const handleMouseUp = () => {
    isDraggingRef.current = false;
    dragNodeRef.current = null;
  };

  const handleClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const rect = canvasRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const hitNode = findNodeAt(x, y);
    if (onSelectNode) {
      onSelectNode(hitNode);
    }
  };

  const handleWheel = (e: React.WheelEvent<HTMLCanvasElement>) => {
    e.preventDefault();
    const zoomFactor = e.deltaY < 0 ? 1.12 : 0.88;
    setZoom((prevZoom) => {
      const nextZoom = Math.min(Math.max(prevZoom * zoomFactor, 0.25), 3.5);
      return nextZoom;
    });
  };

  const resetView = () => {
    setPan({ x: 0, y: 0 });
    setZoom(1);
  };

  return (
    <div ref={containerRef} className={`relative flex h-full w-full flex-col overflow-hidden rounded-xl border border-border-default bg-[#090d16] ${className}`}>
      {/* Floating Toolbar */}
      <div className="absolute left-4 top-4 z-10 flex flex-wrap items-center gap-2 rounded-lg bg-bg-surface/90 p-1.5 backdrop-blur-md shadow-lg ring-1 ring-border-default">
        <button
          onClick={() => setZoom((z) => Math.min(z * 1.2, 3.5))}
          className="rounded p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary"
          title="Phóng to"
        >
          <ZoomIn className="size-4" />
        </button>
        <button
          onClick={() => setZoom((z) => Math.max(z * 0.8, 0.25))}
          className="rounded p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary"
          title="Thu nhỏ"
        >
          <ZoomOut className="size-4" />
        </button>
        <button
          onClick={resetView}
          className="rounded p-1.5 text-text-muted hover:bg-bg-hover hover:text-text-primary"
          title="Đặt lại khung nhìn"
        >
          <RotateCcw className="size-4" />
        </button>
        <div className="h-4 w-px bg-border-default" />
        <button
          onClick={() => setIsRunning(!isRunning)}
          className={`flex items-center gap-1.5 rounded px-2 py-1 text-xs font-medium transition-colors ${
            isRunning ? "bg-primary/20 text-primary" : "text-text-muted hover:bg-bg-hover"
          }`}
          title={isRunning ? "Tạm dừng mô phỏng vật lý" : "Tiếp tục mô phỏng vật lý"}
        >
          {isRunning ? <Pause className="size-3.5" /> : <Play className="size-3.5" />}
          {isRunning ? "Mô phỏng đang chạy" : "Tạm dừng"}
        </button>
      </div>

      {/* Legend badge */}
      <div className="absolute right-4 top-4 z-10 flex items-center gap-3 rounded-lg bg-bg-surface/90 px-3 py-1.5 text-xs text-text-secondary backdrop-blur-md shadow ring-1 ring-border-default">
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-red-500 ring-2 ring-red-400/40" />
          Bị chặn (Block)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-amber-500 ring-2 ring-amber-400/40" />
          Xem xét (Review)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-purple-600 ring-2 ring-purple-400/40" />
          Chu trình (Cycle)
        </span>
        <span className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full bg-sky-500 ring-2 ring-sky-400/40" />
          Hợp lệ (Approve)
        </span>
      </div>

      {/* Main HTML5 Canvas */}
      <canvas
        ref={canvasRef}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onClick={handleClick}
        onWheel={handleWheel}
        className="h-full w-full cursor-grab active:cursor-grabbing"
      />

      {/* Hover Tooltip */}
      {hoveredNode && (
        <div
          className="pointer-events-none fixed z-50 -translate-x-1/2 -translate-y-full rounded-lg bg-bg-elevated/95 p-2.5 text-xs text-text-primary shadow-xl ring-1 ring-border-default backdrop-blur-md"
          style={{ left: mousePos.x, top: mousePos.y - 12 }}
        >
          <div className="font-mono font-semibold text-primary">{hoveredNode.id}</div>
          <div className="mt-1 flex items-center gap-2">
            <span>Bậc vào: <b>{hoveredNode.in_degree}</b></span>
            <span>Bậc ra: <b>{hoveredNode.out_degree}</b></span>
          </div>
          <div className="mt-1">
            Tổng giao dịch: <b>{hoveredNode.tx_count}</b>
          </div>
          {hoveredNode.is_in_cycle && (
            <div className="mt-1 flex items-center gap-1 font-semibold text-purple-400">
              <AlertTriangle className="size-3" />
              Thuộc chu trình rửa tiền!
            </div>
          )}
        </div>
      )}
    </div>
  );
}
