import { useCallback, useEffect, useMemo, useState } from "react";
import { api, errorMessage, fetchList } from "../api";
import { Modal, StateBadge } from "../components";
import { useAuth } from "../auth";
import type {
  Workflow,
  WorkflowGraph,
  WorkflowState,
  WorkflowTransition,
  Role,
} from "../types";

const ENTITY_LABELS: Record<string, string> = {
  WORK: "Работа ТОР",
  PLAN: "План ТОР",
  FAULT: "Неисправность",
};

export function WorkflowsPage() {
  const { can } = useAuth();
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [states, setStates] = useState<WorkflowState[]>([]);
  const [transitions, setTransitions] = useState<WorkflowTransition[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [graph, setGraph] = useState<WorkflowGraph | null>(null);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [editingState, setEditingState] = useState<WorkflowState | "new" | null>(null);
  const [editingTransition, setEditingTransition] = useState<WorkflowTransition | "new" | null>(null);

  const editable = can("edit_normative");

  const loadWorkflows = useCallback(() => {
    fetchList<Workflow>("/workflows/")
      .then((data) => {
        setWorkflows(data);
        if (data.length && selectedId === null) setSelectedId(data[0].id);
      })
      .catch((err) => setError(errorMessage(err)));
  }, [selectedId]);

  useEffect(loadWorkflows, [loadWorkflows]);

  useEffect(() => {
    fetchList<Role>("/roles/")
      .then(setRoles)
      .catch(() => undefined);
  }, []);

  const reloadDetails = useCallback(() => {
    if (selectedId === null) return;
    Promise.all([
      fetchList<WorkflowState>("/workflow-states/", { workflow: selectedId }),
      fetchList<WorkflowTransition>("/workflow-transitions/", { workflow: selectedId }),
      api.get<WorkflowGraph>(`/workflows/${selectedId}/graph/`).then(({ data }) => data),
    ])
      .then(([statesData, transitionsData, graphData]) => {
        setStates(statesData);
        setTransitions(transitionsData);
        setGraph(graphData);
      })
      .catch((err) => setError(errorMessage(err)));
  }, [selectedId]);

  useEffect(reloadDetails, [reloadDetails]);

  const selected = workflows.find((workflow) => workflow.id === selectedId) ?? null;
  const stateColor = (id: number) => states.find((state) => state.id === id)?.color ?? "#64748b";

  const removeState = async (state: WorkflowState) => {
    if (!confirm(`Удалить состояние «${state.name}»?`)) return;
    setError("");
    try {
      await api.delete(`/workflow-states/${state.id}/`);
      setMessage(`Состояние «${state.name}» удалено`);
      reloadDetails();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const removeTransition = async (transition: WorkflowTransition) => {
    if (!confirm(`Удалить переход «${transition.name}»?`)) return;
    setError("");
    try {
      await api.delete(`/workflow-transitions/${transition.id}/`);
      setMessage("Переход удалён");
      reloadDetails();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <div>
      <h2>Конструктор состояний</h2>
      <p className="hint" style={{ marginTop: -8 }}>
        Состояния и переходы хранятся в базе данных. Их можно создавать, изменять и удалять —
        код системы при этом не меняется.
      </p>
      {error && <div className="error">{error}</div>}
      {message && <div className="success">{message}</div>}

      <div className="tabs">
        {workflows.map((workflow) => (
          <button
            key={workflow.id}
            className={workflow.id === selectedId ? "active" : ""}
            onClick={() => setSelectedId(workflow.id)}
          >
            {workflow.name}
            <span className="hint" style={{ marginLeft: 6 }}>
              ({ENTITY_LABELS[workflow.entity_type]})
            </span>
          </button>
        ))}
      </div>

      {selected && (
        <>
          {graph && (
            <div className="panel">
              <h3>Схема переходов</h3>
              <WorkflowDiagram graph={graph} />
            </div>
          )}

          <div className="panel">
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <h3>Состояния</h3>
              {editable && (
                <button className="primary" onClick={() => setEditingState("new")}>
                  + Состояние
                </button>
              )}
            </div>
            <table>
              <thead>
                <tr>
                  <th>Код</th>
                  <th>Наименование</th>
                  <th>Цвет</th>
                  <th>Начальное</th>
                  <th>Конечное</th>
                  <th>Порядок</th>
                  <th>Используется</th>
                  {editable && <th />}
                </tr>
              </thead>
              <tbody>
                {states.map((state) => (
                  <tr key={state.id}>
                    <td>
                      <code>{state.code}</code>
                    </td>
                    <td>
                      <StateBadge name={state.name} color={state.color} />
                    </td>
                    <td>
                      <code>{state.color}</code>
                    </td>
                    <td>{state.is_initial ? "да" : "—"}</td>
                    <td>{state.is_final ? "да" : "—"}</td>
                    <td>{state.sort_order}</td>
                    <td>{state.is_used ? "объектами" : "—"}</td>
                    {editable && (
                      <td>
                        <div className="actions">
                          <button onClick={() => setEditingState(state)}>Изменить</button>
                          <button className="danger" onClick={() => removeState(state)}>
                            Удалить
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <div style={{ display: "flex", justifyContent: "space-between" }}>
              <h3>Переходы</h3>
              {editable && (
                <button className="primary" onClick={() => setEditingTransition("new")}>
                  + Переход
                </button>
              )}
            </div>
            <table>
              <thead>
                <tr>
                  <th>Действие</th>
                  <th>Из состояния</th>
                  <th>В состояние</th>
                  <th>Разрешённые роли</th>
                  <th>Комментарий</th>
                  {editable && <th />}
                </tr>
              </thead>
              <tbody>
                {transitions.map((transition) => (
                  <tr key={transition.id}>
                    <td>
                      {transition.name}
                      <div className="hint">
                        <code>{transition.code}</code>
                      </div>
                    </td>
                    <td>
                      <StateBadge
                        name={transition.from_state_name}
                        color={stateColor(transition.from_state)}
                      />
                    </td>
                    <td>
                      <StateBadge
                        name={transition.to_state_name}
                        color={stateColor(transition.to_state)}
                      />
                    </td>
                    <td>
                      {transition.allowed_roles.map((role) => (
                        <span className="chip" key={role.code}>
                          {role.name}
                        </span>
                      ))}
                    </td>
                    <td>{transition.requires_comment ? "обязателен" : "—"}</td>
                    {editable && (
                      <td>
                        <div className="actions">
                          <button onClick={() => setEditingTransition(transition)}>Изменить</button>
                          <button className="danger" onClick={() => removeTransition(transition)}>
                            Удалить
                          </button>
                        </div>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {editingState && selectedId !== null && (
        <StateFormModal
          workflowId={selectedId}
          state={editingState}
          onClose={() => setEditingState(null)}
          onSaved={(text) => {
            setEditingState(null);
            setMessage(text);
            reloadDetails();
          }}
        />
      )}

      {editingTransition && selectedId !== null && (
        <TransitionFormModal
          workflowId={selectedId}
          transition={editingTransition}
          states={states}
          roles={roles}
          onClose={() => setEditingTransition(null)}
          onSaved={(text) => {
            setEditingTransition(null);
            setMessage(text);
            reloadDetails();
          }}
        />
      )}

      {!selected && <p className="hint">Схемы состояний не найдены.</p>}
      {selected && !editable && (
        <p className="hint">
          Редактирование схем доступно администратору и специалисту по нормативным данным ТОР.
        </p>
      )}
      <p className="hint">Состояний: {states.length}, переходов: {transitions.length}</p>
    </div>
  );
}

function StateFormModal({
  workflowId,
  state,
  onClose,
  onSaved,
}: {
  workflowId: number;
  state: WorkflowState | "new";
  onClose: () => void;
  onSaved: (message: string) => void;
}) {
  const isNew = state === "new";
  const [form, setForm] = useState({
    code: isNew ? "" : state.code,
    name: isNew ? "" : state.name,
    description: isNew ? "" : state.description,
    color: isNew ? "#2563eb" : state.color,
    is_initial: isNew ? false : state.is_initial,
    is_final: isNew ? false : state.is_final,
    sort_order: isNew ? 10 : state.sort_order,
    is_active: isNew ? true : state.is_active,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      if (isNew) {
        await api.post("/workflow-states/", { workflow: workflowId, ...form });
        onSaved(`Состояние «${form.name}» создано`);
      } else {
        await api.patch(`/workflow-states/${state.id}/`, form);
        onSaved(`Состояние «${form.name}» изменено`);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title={isNew ? "Новое состояние" : "Изменение состояния"}
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.code || !form.name} onClick={submit}>
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="row">
        <div className="field">
          <label>Код (латиницей, без пробелов)</label>
          <input
            value={form.code}
            onChange={(event) => setForm({ ...form, code: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Порядок</label>
          <input
            type="number"
            value={form.sort_order}
            onChange={(event) => setForm({ ...form, sort_order: Number(event.target.value) })}
          />
        </div>
      </div>
      <div className="field">
        <label>Наименование</label>
        <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
      </div>
      <div className="field">
        <label>Описание</label>
        <textarea
          rows={2}
          value={form.description}
          onChange={(event) => setForm({ ...form, description: event.target.value })}
        />
      </div>
      <div className="row">
        <div className="field">
          <label>Цвет</label>
          <input
            type="color"
            value={form.color}
            onChange={(event) => setForm({ ...form, color: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Признаки</label>
          <label style={{ display: "block", color: "inherit" }}>
            <input
              type="checkbox"
              style={{ width: "auto", marginRight: 6 }}
              checked={form.is_initial}
              onChange={(event) => setForm({ ...form, is_initial: event.target.checked })}
            />
            начальное
          </label>
          <label style={{ display: "block", color: "inherit" }}>
            <input
              type="checkbox"
              style={{ width: "auto", marginRight: 6 }}
              checked={form.is_final}
              onChange={(event) => setForm({ ...form, is_final: event.target.checked })}
            />
            конечное
          </label>
        </div>
      </div>
    </Modal>
  );
}

function TransitionFormModal({
  workflowId,
  transition,
  states,
  roles,
  onClose,
  onSaved,
}: {
  workflowId: number;
  transition: WorkflowTransition | "new";
  states: WorkflowState[];
  roles: Role[];
  onClose: () => void;
  onSaved: (message: string) => void;
}) {
  const isNew = transition === "new";
  const [form, setForm] = useState({
    code: isNew ? "" : transition.code,
    name: isNew ? "" : transition.name,
    from_state: isNew ? states[0]?.id ?? 0 : transition.from_state,
    to_state: isNew ? states[1]?.id ?? states[0]?.id ?? 0 : transition.to_state,
    requires_comment: isNew ? false : transition.requires_comment,
    is_active: isNew ? true : transition.is_active,
  });
  const [roleCodes, setRoleCodes] = useState<string[]>(
    isNew ? [] : transition.allowed_roles.map((role) => role.code),
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const toggleRole = (code: string) => {
    setRoleCodes((prev) => (prev.includes(code) ? prev.filter((item) => item !== code) : [...prev, code]));
  };

  const previewFrom = useMemo(() => states.find((state) => state.id === form.from_state), [states, form.from_state]);
  const previewTo = useMemo(() => states.find((state) => state.id === form.to_state), [states, form.to_state]);

  const submit = async () => {
    setBusy(true);
    setError("");
    const payload = { workflow: workflowId, ...form, allowed_role_codes: roleCodes };
    try {
      if (isNew) {
        await api.post("/workflow-transitions/", payload);
        onSaved(`Переход «${form.name}» создан`);
      } else {
        await api.patch(`/workflow-transitions/${transition.id}/`, payload);
        onSaved(`Переход «${form.name}» изменён`);
      }
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title={isNew ? "Новый переход" : "Изменение перехода"}
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button
            className="primary"
            disabled={busy || !form.code || !form.name || form.from_state === form.to_state}
            onClick={submit}
          >
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="row">
        <div className="field">
          <label>Код</label>
          <input value={form.code} onChange={(event) => setForm({ ...form, code: event.target.value })} />
        </div>
        <div className="field">
          <label>Название действия (на кнопке)</label>
          <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
        </div>
      </div>
      <div className="row">
        <div className="field">
          <label>Из состояния</label>
          <select
            value={form.from_state}
            onChange={(event) => setForm({ ...form, from_state: Number(event.target.value) })}
          >
            {states.map((state) => (
              <option key={state.id} value={state.id}>
                {state.name}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label>В состояние</label>
          <select
            value={form.to_state}
            onChange={(event) => setForm({ ...form, to_state: Number(event.target.value) })}
          >
            {states.map((state) => (
              <option key={state.id} value={state.id}>
                {state.name}
              </option>
            ))}
          </select>
        </div>
      </div>
      <p className="hint">
        {previewFrom && previewTo ? (
          <>
            <StateBadge name={previewFrom.name} color={previewFrom.color} /> →{" "}
            <StateBadge name={previewTo.name} color={previewTo.color} />
          </>
        ) : (
          "Выберите состояния"
        )}
      </p>
      <div className="field">
        <label>Переход разрешён ролям</label>
        {roles.map((role) => (
          <label key={role.code} style={{ display: "block", color: "inherit" }}>
            <input
              type="checkbox"
              style={{ width: "auto", marginRight: 6 }}
              checked={roleCodes.includes(role.code)}
              onChange={() => toggleRole(role.code)}
            />
            {role.name}
          </label>
        ))}
        {roleCodes.length === 0 && (
          <p className="hint">Если роли не выбраны, переход будет доступен только суперпользователю.</p>
        )}
      </div>
      <label style={{ display: "block", color: "inherit" }}>
        <input
          type="checkbox"
          style={{ width: "auto", marginRight: 6 }}
          checked={form.requires_comment}
          onChange={(event) => setForm({ ...form, requires_comment: event.target.checked })}
        />
        требовать комментарий
      </label>
    </Modal>
  );
}

function WorkflowDiagram({ graph }: { graph: WorkflowGraph }) {
  const ordered = [...graph.nodes];
  const width = 180;
  const height = 62;
  const gapX = 186;
  const gapY = 46;
  const nodesPerRow = 3;
  const positions = new Map<number, { x: number; y: number }>();

  ordered.forEach((node, index) => {
    positions.set(node.id, {
      x: 30 + (index % nodesPerRow) * (width + gapX),
      y: 30 + Math.floor(index / nodesPerRow) * (height + gapY),
    });
  });

  const rows = Math.ceil(ordered.length / nodesPerRow);
  const svgWidth = 30 * 2 + Math.min(nodesPerRow, ordered.length) * width + (Math.min(nodesPerRow, ordered.length) - 1) * gapX;
  const svgHeight = 30 * 2 + rows * height + (rows - 1) * gapY;

  return (
    <div className="graph-wrap">
      <svg width={svgWidth} height={svgHeight} role="img" aria-label="Граф состояний">
        <defs>
          <marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">
            <path className="arrow" d="M0,0 L10,4 L0,8 z" fill="#64748b" />
          </marker>
        </defs>
        {graph.edges.map((edge) => {
          const from = positions.get(edge.from);
          const to = positions.get(edge.to);
          if (!from || !to) return null;
          const sameRow = from.y === to.y;
          const x1 = sameRow ? from.x + width : from.x + width / 2;
          const y1 = sameRow ? from.y + height / 2 : from.y + height;
          const x2 = sameRow ? to.x : to.x + width / 2;
          const y2 = sameRow ? to.y + height / 2 : to.y;
          return (
            <g key={edge.id}>
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke="#94a3b8"
                strokeWidth="2"
                markerEnd="url(#arrow)"
              />
              <text
                className="graph-muted"
                x={sameRow ? (x1 + x2) / 2 : (x1 + x2) / 2 + 6}
                y={sameRow ? y1 - 7 : (y1 + y2) / 2}
                textAnchor={sameRow ? "middle" : "start"}
                fontSize="11"
                fill="#64748b"
              >
                {edge.name}
              </text>
            </g>
          );
        })}
        {graph.nodes.map((node) => {
          const position = positions.get(node.id);
          if (!position) return null;
          return (
            <g key={node.id}>
              <rect
                className="state-box"
                x={position.x}
                y={position.y}
                width={width}
                height={height}
                rx="10"
                fill="#fff"
                stroke={node.color}
                strokeWidth={node.is_initial ? 4 : 2}
              />
              <text x={position.x + 12} y={position.y + 25} fontSize="13" fontWeight="600" fill="#0f172a">
                {node.name}
              </text>
              <text
                className="graph-muted"
                x={position.x + 12}
                y={position.y + 44}
                fontSize="11"
                fill="#64748b"
              >
                {node.code}
                {node.is_initial ? " · начальное" : ""}
                {node.is_final ? " · конечное" : ""}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
