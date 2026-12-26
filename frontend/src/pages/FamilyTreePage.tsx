import { useMemo, useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  Background,
  Controls,
  MarkerType,
  ReactFlow,
  type Edge,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { ArrowRight, Download, Link2, Network, Plus, Printer, Trash2 } from 'lucide-react';
import { api } from '../lib/api';
import type { FamilyTree, KinshipResult, RelationType, TreeNode } from '../types/api';
import { Badge, Button, Card, Dialog, EmptyState, Label, Select } from '../components/ui';

export function FamilyTreePage() {
  const qc = useQueryClient();
  const [selectedNode, setSelectedNode] = useState<TreeNode | null>(null);
  const [edgeOpen, setEdgeOpen] = useState(false);

  const [fromId, setFromId] = useState('');
  const [toId, setToId] = useState('');
  const [relationType, setRelationType] = useState<RelationType>('parent');
  const [edgeError, setEdgeError] = useState<string | null>(null);
  const [gedBusy, setGedBusy] = useState(false);

  const handleExportGedcom = async () => {
    setGedBusy(true);
    try {
      const ged = await api.get<string>('/api/v1/relatives/export.ged');
      const blob = new Blob([ged], { type: 'text/plain;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `aangan-family-tree-${new Date().toISOString().slice(0, 10)}.ged`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setEdgeError(err instanceof Error ? err.message : 'Could not export GEDCOM file.');
    } finally {
      setGedBusy(false);
    }
  };

  // Kinship Explorer
  const [checkFrom, setCheckFrom] = useState('');
  const [checkTo, setCheckTo] = useState('');
  const [kinshipResult, setKinshipResult] = useState<KinshipResult | null>(null);
  const [kinshipError, setKinshipError] = useState<string | null>(null);

  const { data: tree, isLoading, error, refetch } = useQuery({
    queryKey: ['tree'],
    queryFn: () => api.get<FamilyTree>('/api/v1/relationships/tree'),
  });

  const addEdgeMut = useMutation({
    mutationFn: () =>
      api.post('/api/v1/relationships', {
        from_relative_id: fromId,
        to_relative_id: toId,
        relation_type: relationType,
      }),
    onSuccess: () => {
      setEdgeOpen(false);
      setEdgeError(null);
      void qc.invalidateQueries({ queryKey: ['tree'] });
      void qc.invalidateQueries({ queryKey: ['relatives'] });
    },
    onError: (err) => setEdgeError(err instanceof Error ? err.message : 'Could not add connection.'),
  });

  const deleteEdgeMut = useMutation({
    mutationFn: (edgeId: string) => api.del(`/api/v1/relationships/${edgeId}`),
    onError: (err) => setEdgeError(err instanceof Error ? err.message : 'Could not remove connection.'),
    onSuccess: () => {
      setEdgeError(null);
      void qc.invalidateQueries({ queryKey: ['tree'] });
      void qc.invalidateQueries({ queryKey: ['relatives'] });
    },
  });

  const runKinshipCheck = async (e: FormEvent) => {
    e.preventDefault();
    if (!checkTo) return;
    setKinshipError(null);
    try {
      const params = new URLSearchParams({ to_id: checkTo });
      if (checkFrom) params.set('from_id', checkFrom);
      const res = checkFrom
        ? await api.get<KinshipResult>(
            `/api/v1/relatives/kinship-path?from_id=${encodeURIComponent(checkFrom)}&to_id=${encodeURIComponent(checkTo)}`
          )
        : await api.get<KinshipResult>(`/api/v1/relationships/kinship?${params.toString()}`);
      setKinshipResult(res);
    } catch (err) {
      setKinshipResult(null);
      setKinshipError(err instanceof Error ? err.message : 'Could not calculate relationship.');
    }
  };

  const highlightedNames = useMemo(
    () => new Set((kinshipResult?.path_names ?? []).map((s) => s.trim())),
    [kinshipResult]
  );

  const { rfNodes, rfEdges } = useMemo(() => {
    if (!tree || tree.nodes.length === 0) return { rfNodes: [] as Node[], rfEdges: [] as Edge[] };

    const highlightedIds = new Set(
      highlightedNames.size > 0
        ? tree.nodes.filter((n) => highlightedNames.has(n.full_name.trim())).map((n) => n.id)
        : []
    );

    const byGen = new Map<number, TreeNode[]>();
    tree.nodes.forEach((n) => {
      const list = byGen.get(n.generation) ?? [];
      list.push(n);
      byGen.set(n.generation, list);
    });

    const sortedGens = Array.from(byGen.keys()).sort((a, b) => a - b);
    const nodes: Node[] = [];

    sortedGens.forEach((gen, rowIdx) => {
      const row = (byGen.get(gen) ?? []).sort((a, b) => Number(b.is_self) - Number(a.is_self) || a.full_name.localeCompare(b.full_name));
      const rowWidth = row.length * 244;
      row.forEach((person, colIdx) => {
        const isHighlighted = highlightedIds.has(person.id);
        const dimmed = highlightedIds.size > 0 && !isHighlighted;
        nodes.push({
          id: person.id,
          position: {
            x: colIdx * 244 - rowWidth / 2 + 122,
            y: rowIdx * 175,
          },
          data: {
            label: (
              <div className="text-left">
                <div className="flex items-center justify-between gap-1">
                  <span className="font-display text-base font-semibold text-ink">
                    {person.full_name}
                  </span>
                  {person.is_self && (
                    <span className="rounded-full bg-tulsi px-1.5 py-0.5 text-[10px] font-medium text-white">
                      You
                    </span>
                  )}
                </div>
                <div className="mt-0.5 text-xs font-medium text-tulsi">
                  {person.indian_label && !person.is_self
                    ? person.indian_label
                    : person.display_relationship}
                </div>
                {person.city && (
                  <div className="mt-0.5 text-[10px] text-ink-muted">{person.city}</div>
                )}
              </div>
            ),
          },
          style: {
            width: 196,
            borderRadius: 16,
            padding: '10px 14px',
            border: isHighlighted
              ? '2.5px solid #a6522c'
              : person.is_self
              ? '2px solid #2f5a45'
              : '1px solid #cfc6b6',
            backgroundColor: isHighlighted ? '#fdf3ee' : person.is_self ? '#e6efe9' : '#ffffff',
            opacity: dimmed ? 0.45 : 1,
            boxShadow: isHighlighted
              ? '0 4px 16px rgba(166,82,44,0.22)'
              : '0 2px 10px rgba(31,36,32,0.06)',
            cursor: 'pointer',
          },
        });
      });
    });

    const pathPairs = new Set<string>();
    const pNames = (kinshipResult?.path_names ?? []).map((s) => s.trim());
    for (let i = 0; i < pNames.length - 1; i += 1) {
      pathPairs.add(`${pNames[i]}|${pNames[i + 1]}`);
      pathPairs.add(`${pNames[i + 1]}|${pNames[i]}`);
    }
    const nameById = new Map(tree.nodes.map((n) => [n.id, n.full_name.trim()]));

    const edges: Edge[] = tree.edges.map((e) => {
      const a = nameById.get(e.source) ?? '';
      const b = nameById.get(e.target) ?? '';
      const onPath = pathPairs.has(`${a}|${b}`);
      return {
        id: e.id,
        source: e.source,
        target: e.target,
        label: e.relation_type === 'parent' ? undefined : e.label,
        type: 'smoothstep',
        animated: onPath,
        markerEnd: e.relation_type === 'parent' ? { type: MarkerType.ArrowClosed, color: onPath ? '#a6522c' : '#2f5a45' } : undefined,
        style: {
          stroke: onPath
            ? '#a6522c'
            : e.relation_type === 'spouse'
            ? '#a6522c'
            : e.relation_type === 'sibling'
            ? '#6c7c70'
            : '#2f5a45',
          strokeWidth: onPath ? 3 : e.relation_type === 'parent' ? 2 : 1.75,
          opacity: highlightedIds.size > 0 && !onPath ? 0.25 : 1,
          strokeDasharray: e.relation_type === 'spouse' ? '5 4' : undefined,
        },
        labelStyle: { fontSize: 10, fill: '#535c54', fontWeight: 500 },
        labelBgStyle: { fill: '#faf7f1', fillOpacity: 0.9 },
      };
    });

    return { rfNodes: nodes, rfEdges: edges };
  }, [tree, highlightedNames]);

  if (isLoading) {
    return <div className="h-[520px] animate-pulse rounded-2xl bg-courtyard" />;
  }

  if (error) {
    return (
      <Card role="alert" className="p-8 text-center">
        <p className="text-sm text-clay-red">Could not load your family tree. Please try again.</p>
        <Button className="mt-4" variant="outline" onClick={() => void refetch()}>
          Retry
        </Button>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-ink sm:text-4xl">Family Tree</h1>
          <p className="mt-1 text-sm text-ink-muted">
            Interactive map laid out by generation. Kinship labels are computed deterministically from these edges.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            disabled={gedBusy || !tree || tree.nodes.length === 0}
            onClick={() => void handleExportGedcom()}
          >
            <Download className="h-4 w-4" />
            {gedBusy ? 'Exporting...' : 'Export GEDCOM (.ged)'}
          </Button>
          <Button
            onClick={() => {
              setFromId(tree?.nodes[0]?.id ?? '');
              setToId(tree?.nodes[1]?.id ?? '');
              setEdgeError(null);
              setEdgeOpen(true);
            }}
            disabled={!tree || tree.nodes.length < 2}
          >
            <Plus className="h-4 w-4" />
            Connect relatives
          </Button>
        </div>
      </div>

      {!tree || tree.nodes.length <= 1 ? (
        <EmptyState
          icon={<Network className="h-6 w-6" />}
          title="Your family tree is waiting to grow"
          description="Add a couple of relatives first, then connect parent, spouse, or sibling links to see Indian & English Rishta labels automatically."
          action={
            <Link to="/relatives">
              <Button>Add relatives</Button>
            </Link>
          }
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="min-w-0 lg:col-span-2">
            <Card className="overflow-hidden">
              <div className="h-[460px] w-full bg-ivory md:h-[540px]">
                <ReactFlow
                  nodes={rfNodes}
                  edges={rfEdges}
                  fitView
                  fitViewOptions={{ padding: 0.2 }}
                  onNodeClick={(_ev, node) => {
                    const found = tree.nodes.find((n) => n.id === node.id) ?? null;
                    setSelectedNode(found);
                  }}
                >
                  <Background color="#d6cebf" gap={22} size={1} />
                  <Controls showInteractive={false} />
                </ReactFlow>
              </div>
              <div className="flex flex-wrap items-center gap-4 border-t border-line bg-surface px-4 py-2.5 text-xs text-ink-muted">
                <span className="inline-flex items-center gap-1.5">
                  <span className="inline-block h-0.5 w-5 bg-tulsi" /> Parent → Child
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="inline-block h-0.5 w-5 border-t-2 border-dashed border-terracotta" /> Spouse
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="inline-block h-0.5 w-5 bg-[#6c7c70]" /> Sibling
                </span>
              </div>
            </Card>
          </div>

          <div className="min-w-0 space-y-5">
            {/* Selected Person Card */}
            <Card className="p-5">
              <h2 className="font-display mb-2 text-xl font-semibold text-ink">
                {selectedNode ? selectedNode.full_name : 'Select a person'}
              </h2>
              {selectedNode ? (
                <div className="space-y-3 text-sm">
                  <div>
                    <p className="font-medium text-tulsi">{selectedNode.display_relationship}</p>
                    <Badge tone={selectedNode.confidence === 'exact' ? 'tulsi' : 'ochre'} className="mt-1">
                      Confidence: {selectedNode.confidence}
                    </Badge>
                  </div>
                  <Link to={`/relatives/${selectedNode.id}`}>
                    <Button size="sm" className="w-full">
                      Open preparation card
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </Link>
                </div>
              ) : (
                <p className="text-xs text-ink-muted">
                  Tap any person card in the tree to view their derived relationship or jump to their profile.
                </p>
              )}
            </Card>

            {/* Deterministic Kinship Explorer */}
            <Card className="p-5">
              <h2 className="font-display mb-1 text-xl font-semibold text-ink">Rishta Explorer</h2>
              <p className="mb-3 text-xs text-ink-muted">
                Inspect the exact deterministic path between any two family members.
              </p>
              <form onSubmit={runKinshipCheck} className="space-y-3">
                <div>
                  <Label htmlFor="kin-from">From</Label>
                  <Select id="kin-from" value={checkFrom} onChange={(e) => setCheckFrom(e.target.value)}>
                    <option value="">You (Self)</option>
                    {tree.nodes.map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.full_name}
                      </option>
                    ))}
                  </Select>
                </div>
                <div>
                  <Label htmlFor="kin-to">To</Label>
                  <Select id="kin-to" value={checkTo} onChange={(e) => setCheckTo(e.target.value)}>
                    <option value="">Choose relative...</option>
                    {tree.nodes.map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.full_name}
                      </option>
                    ))}
                  </Select>
                </div>
                <Button type="submit" size="sm" variant="outline" className="w-full" disabled={!checkTo}>
                  Calculate relationship
                </Button>
              </form>
              {kinshipError && (
                <p role="alert" className="mt-3 rounded-xl bg-clay-red-soft p-2.5 text-xs text-clay-red">
                  {kinshipError}
                </p>
              )}
              {kinshipResult && (
                <div className="mt-3 rounded-xl bg-tulsi-soft/55 p-3 text-xs">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold text-tulsi">
                      {kinshipResult.indian_label
                        ? `${kinshipResult.indian_label} · ${kinshipResult.english_label}`
                        : kinshipResult.english_label}
                    </p>
                    <button
                      type="button"
                      onClick={() => setKinshipResult(null)}
                      className="cursor-pointer text-[11px] text-ink-muted hover:text-ink hover:underline"
                    >
                      Clear
                    </button>
                  </div>
                  <p className="mt-1 text-ink-muted">{kinshipResult.explanation}</p>
                  {kinshipResult.path_names.length > 0 && (
                    <p className="mt-1.5 text-[11px] font-medium text-ink">
                      Path highlighted: {kinshipResult.path_names.join(' → ')}
                    </p>
                  )}
                </div>
              )}
              <Button
                type="button"
                size="sm"
                variant="ghost"
                className="mt-2 w-full"
                onClick={() => window.print()}
              >
                <Printer className="h-3.5 w-3.5" />
                Print / save PDF tree
              </Button>
            </Card>

            {/* Existing Connections */}
            <Card className="p-5">
              <h2 className="font-display mb-2 text-lg font-semibold text-ink">
                Connections ({tree.edges.length})
              </h2>
              {tree.edges.length === 0 ? (
                <p className="text-xs text-ink-muted">No edges added yet.</p>
              ) : (
                <ul className="max-h-52 space-y-1.5 overflow-y-auto pr-1 text-xs">
                  {tree.edges.map((e) => {
                    const srcName = tree.nodes.find((n) => n.id === e.source)?.full_name ?? '?';
                    const dstName = tree.nodes.find((n) => n.id === e.target)?.full_name ?? '?';
                    return (
                      <li
                        key={e.id}
                        className="flex items-center justify-between gap-2 rounded-lg bg-courtyard/60 px-2.5 py-1.5"
                      >
                        <span className="truncate text-ink">
                          {srcName} <span className="text-ink-muted">({e.label})</span> {dstName}
                        </span>
                        <button
                          type="button"
                          onClick={() => deleteEdgeMut.mutate(e.id)}
                          aria-label={`Remove ${e.label} connection between ${srcName} and ${dstName}`}
                          className="cursor-pointer text-ink-muted hover:text-clay-red"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
            </Card>
          </div>
        </div>
      )}

      <Dialog
        open={edgeOpen}
        onOpenChange={setEdgeOpen}
        title="Connect two relatives"
        description="Structured edges power the family tree and deterministic Indian & English kinship terms."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addEdgeMut.mutate();
          }}
          className="space-y-4"
        >
          <div>
            <Label htmlFor="edge-from">First person</Label>
            <Select id="edge-from" value={fromId} onChange={(e) => setFromId(e.target.value)}>
              {tree?.nodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.full_name}
                </option>
              ))}
            </Select>
          </div>
          <div>
            <Label htmlFor="edge-type">Relationship</Label>
            <Select
              id="edge-type"
              value={relationType}
              onChange={(e) => setRelationType(e.target.value as RelationType)}
            >
              <option value="parent">is parent of</option>
              <option value="spouse">is spouse / partner of</option>
              <option value="sibling">is sibling of</option>
            </Select>
          </div>
          <div>
            <Label htmlFor="edge-to">Second person</Label>
            <Select id="edge-to" value={toId} onChange={(e) => setToId(e.target.value)}>
              {tree?.nodes.map((n) => (
                <option key={n.id} value={n.id}>
                  {n.full_name}
                </option>
              ))}
            </Select>
          </div>
          {edgeError && <p className="text-sm text-clay-red">{edgeError}</p>}
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setEdgeOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={addEdgeMut.isPending}>
              <Link2 className="h-4 w-4" />
              Save connection
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
