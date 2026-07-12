"use client";

import { useEffect, useMemo, useState } from "react";
import { CircleAlert, Database, GitFork, LoaderCircle } from "lucide-react";
import { Alert, PageHeading, Panel, SectionHeader } from "@/components/ui";
import { useApp } from "@/lib/app-context";
import { api } from "@/lib/api";
import type { GraphNeighbourhood, GraphNode } from "@/lib/types";

const typeOrder = { source: 0, revision: 1, claim: 2 } as const;

export default function GraphPage() {
  const { persona, data, mode } = useApp();
  const [sourceId, setSourceId] = useState("");
  const [hops, setHops] = useState(2);
  const [direction, setDirection] = useState<"out" | "in" | "both">("out");
  const [graph, setGraph] = useState<GraphNeighbourhood>();
  const [selected, setSelected] = useState<GraphNode>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { if (!sourceId && data.sources[0]) setSourceId(data.sources[0].id); }, [data.sources, sourceId]);
  useEffect(() => {
    if (!sourceId || mode !== "live") return;
    let current = true;
    setLoading(true); setError(""); setSelected(undefined);
    api.graphNeighbourhood("source", sourceId, hops, direction, persona)
      .then((value) => { if (current) setGraph(value); })
      .catch((problem: Error) => { if (current) { setGraph(undefined); setError(problem.message); } })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [direction, hops, mode, persona, sourceId]);

  return <>
    <PageHeading eyebrow="Permission-filtered projection" title="Evidence graph" description="Explore authorised sources, revisions and governed claims through bounded relationships." />
    <Panel className="graph-panel">
      <SectionHeader title="Graph neighbourhood" count={graph?.nodes.length ?? 0} description={graph ? `Projection generation ${graph.projection_checkpoint.generation} · ledger ${graph.projection_checkpoint.ledger_version}` : "Choose a source to explore"} />
      <div className="graph-toolbar">
        <label>Start source<select value={sourceId} onChange={(event) => setSourceId(event.target.value)}><option value="">Select a source…</option>{data.sources.map((source) => <option key={source.id} value={source.id}>{source.name}</option>)}</select></label>
        <label>Depth<select value={hops} onChange={(event) => setHops(Number(event.target.value))}><option value={1}>1 hop</option><option value={2}>2 hops</option><option value={3}>3 hops</option></select></label>
        <label>Direction<select value={direction} onChange={(event) => setDirection(event.target.value as typeof direction)}><option value="out">Outgoing</option><option value="both">Both</option><option value="in">Incoming</option></select></label>
        <div className="graph-legend" aria-label="Node types"><span className="source" />Source <span className="revision" />Revision <span className="claim" />Claim</div>
      </div>
      {mode !== "live" ? <div className="graph-message"><CircleAlert /><strong>Live graph unavailable</strong><span>The projection is only shown when the API is connected.</span></div>
        : loading ? <div className="graph-message"><LoaderCircle className="spin" /><strong>Loading neighbourhood…</strong></div>
        : error ? <div className="graph-alert"><Alert tone="warning" title="Graph could not be loaded">{error}</Alert></div>
        : graph && graph.nodes.length ? <GraphCanvas graph={graph} selected={selected} onSelect={setSelected} />
        : <div className="graph-message"><Database /><strong>No graph nodes to display</strong><span>Select an authorised source above.</span></div>}
      {selected && <div className="graph-selection"><span className={`graph-node-mark ${selected.type}`}><GitFork /></span><div><strong>{selected.label}</strong><small>{selected.type} · {selected.resource_id}</small></div><code>{selected.content_hash.slice(0, 16)}…</code></div>}
    </Panel>
  </>;
}

function GraphCanvas({ graph, selected, onSelect }: { graph: GraphNeighbourhood; selected?: GraphNode; onSelect: (node: GraphNode) => void }) {
  const layout = useMemo(() => {
    const columns = (["source", "revision", "claim"] as const).map((type) => graph.nodes.filter((node) => node.type === type));
    const width = 1000, height = Math.max(390, Math.max(...columns.map((items) => items.length), 1) * 94 + 80);
    const positions = new Map<string, { x: number; y: number }>();
    columns.forEach((items, column) => items.forEach((node, index) => positions.set(node.id, { x: 145 + typeOrder[node.type] * 355, y: height / (items.length + 1) * (index + 1) })));
    return { width, height, positions };
  }, [graph.nodes]);
  return <div className="graph-canvas"><svg viewBox={`0 0 ${layout.width} ${layout.height}`} role="img" aria-label={`Graph with ${graph.nodes.length} nodes and ${graph.edges.length} relationships`}>
    <defs><marker id="graph-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" /></marker></defs>
    {graph.edges.map((edge) => { const from = layout.positions.get(edge.from_node_id), to = layout.positions.get(edge.to_node_id); if (!from || !to) return null; const mid = (from.x + to.x) / 2; return <g className="graph-edge" key={edge.id}><path d={`M ${from.x + 61} ${from.y} C ${mid} ${from.y}, ${mid} ${to.y}, ${to.x - 61} ${to.y}`} markerEnd="url(#graph-arrow)" /><text x={mid} y={(from.y + to.y) / 2 - 7} textAnchor="middle">{edge.relationship_type}</text></g>; })}
    {graph.nodes.map((node) => { const point = layout.positions.get(node.id)!; return <g key={node.id} className={`graph-node ${node.type}${selected?.id === node.id ? " selected" : ""}`} onClick={() => onSelect(node)} role="button" aria-label={`${node.type}: ${node.label}`}>
      <circle cx={point.x} cy={point.y} r="57" /><text className="node-type" x={point.x} y={point.y - 8} textAnchor="middle">{node.type}</text><text x={point.x} y={point.y + 13} textAnchor="middle">{shorten(node.label)}</text>
    </g>; })}
  </svg></div>;
}

function shorten(label: string) { return label.length > 22 ? `${label.slice(0, 20)}…` : label; }
