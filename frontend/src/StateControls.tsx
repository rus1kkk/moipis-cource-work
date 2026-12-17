import { useEffect, useState } from "react";
import { api, errorMessage } from "./api";
import { Loading, Modal, StateBadge, formatDateTime } from "./components";
import type { HistoryEntry, TransitionOption } from "./types";

/**
 * Блок управления состоянием объекта. Кнопки строятся ИСКЛЮЧИТЕЛЬНО по ответу
 * сервера: если администратор добавит новое состояние и переход, они появятся
 * здесь без изменений в коде фронтенда.
 */
export function StateControls({
  resource,
  objectId,
  currentState,
  onChanged,
}: {
  resource: string;
  objectId: number;
  currentState: { name: string; color: string } | null;
  onChanged?: () => void;
}) {
  const [transitions, setTransitions] = useState<TransitionOption[]>([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<TransitionOption | null>(null);
  const [comment, setComment] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const load = () => {
    setLoading(true);
    api
      .get<TransitionOption[]>(`/${resource}/${objectId}/transitions/`)
      .then(({ data }) => setTransitions(data))
      .catch((err) => setError(errorMessage(err)))
      .finally(() => setLoading(false));
  };

  useEffect(load, [resource, objectId]);

  const submit = async () => {
    if (!selected) return;
    setBusy(true);
    setError("");
    try {
      await api.post(`/${resource}/${objectId}/transition/`, {
        transition_id: selected.id,
        comment,
      });
      setSelected(null);
      setComment("");
      load();
      onChanged?.();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Loading text="Загрузка переходов…" />;

  return (
    <div>
      <div style={{ marginBottom: 12 }}>
        <span className="hint" style={{ marginRight: 8 }}>Текущее состояние:</span>
        {currentState ? <StateBadge name={currentState.name} color={currentState.color} /> : "—"}
      </div>
      {error && <div className="error">{error}</div>}
      {transitions.length === 0 && (
        <p className="hint">Из этого состояния переходов нет — оно конечное.</p>
      )}
      <div className="actions">
        {transitions.map((transition) => (
          <button
            key={transition.id}
            className={transition.allowed ? "primary" : ""}
            disabled={!transition.allowed}
            title={transition.denied_reason ?? transition.name}
            onClick={() => {
              setSelected(transition);
              setComment("");
            }}
          >
            {transition.name} → {transition.to_state.name}
          </button>
        ))}
      </div>

      {selected && (
        <Modal
          title={selected.name}
          onClose={() => setSelected(null)}
          footer={
            <>
              <button onClick={() => setSelected(null)}>Отмена</button>
              <button
                className="primary"
                disabled={busy || (selected.requires_comment && !comment.trim())}
                onClick={submit}
              >
                Выполнить переход
              </button>
            </>
          }
        >
          <p>
            Состояние изменится:{" "}
            <StateBadge name={currentState?.name ?? ""} color={currentState?.color ?? "#64748b"} />{" "}
            → <StateBadge name={selected.to_state.name} color={selected.to_state.color} />
          </p>
          {selected.allowed_roles.length > 0 && (
            <p className="hint">
              Переход разрешён ролям:{" "}
              {selected.allowed_roles.map((role) => (
                <span className="chip" key={role.code}>{role.name}</span>
              ))}
            </p>
          )}
          <div className="field">
            <label>
              Комментарий{selected.requires_comment ? " (обязательно)" : ""}
            </label>
            <textarea rows={3} value={comment} onChange={(event) => setComment(event.target.value)} />
          </div>
        </Modal>
      )}
    </div>
  );
}

export function StateHistory({
  resource,
  objectId,
  refreshKey = 0,
}: {
  resource: string;
  objectId: number;
  refreshKey?: number;
}) {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<HistoryEntry[]>(`/${resource}/${objectId}/history/`)
      .then(({ data }) => setEntries(data))
      .catch((err) => setError(errorMessage(err)));
  }, [resource, objectId, refreshKey]);

  if (error) return <div className="error">{error}</div>;
  if (entries.length === 0) return <p className="hint">Переходов пока не было.</p>;

  return (
    <ul className="timeline">
      {entries.map((entry) => (
        <li key={entry.id}>
          <div>
            {entry.from_state_name ? (
              <>
                <b>{entry.from_state_name}</b> →{" "}
              </>
            ) : (
              <span className="hint">создание → </span>
            )}
            <StateBadge name={entry.to_state_name} color={entry.to_state_color} />
            {entry.transition_name && <span className="hint"> · {entry.transition_name}</span>}
          </div>
          <div className="hint">
            {formatDateTime(entry.created_at)} · {entry.user_name}
          </div>
          {entry.comment && <div>{entry.comment}</div>}
        </li>
      ))}
    </ul>
  );
}
