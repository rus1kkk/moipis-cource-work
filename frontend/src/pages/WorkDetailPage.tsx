import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, errorMessage, fetchList } from "../api";
import { Modal, formatDate, formatDateTime } from "../components";
import { StateControls, StateHistory } from "../StateControls";
import type { Assignment, Diagnosis, MaintenanceWork, ModelParameter } from "../types";

export function WorkDetailPage() {
  const { id } = useParams();
  const workId = Number(id);
  const [work, setWork] = useState<MaintenanceWork | null>(null);
  const [diagnoses, setDiagnoses] = useState<Diagnosis[]>([]);
  const [error, setError] = useState("");
  const [showExecution, setShowExecution] = useState(false);
  const [showDiagnosis, setShowDiagnosis] = useState(false);
  const [historyKey, setHistoryKey] = useState(0);

  const load = useCallback(() => {
    api
      .get<MaintenanceWork>(`/works/${workId}/`)
      .then(({ data }) => setWork(data))
      .catch((err) => setError(errorMessage(err)));
    fetchList<Diagnosis>("/diagnoses/", { work: workId })
      .then(setDiagnoses)
      .catch(() => undefined);
  }, [workId]);

  useEffect(load, [load]);

  if (error) return <div className="error">{error}</div>;
  if (!work) return <p className="hint">Загрузка…</p>;

  return (
    <div>
      <p>
        <Link to="/works">← К списку работ</Link>
      </p>
      <h2>
        Работа #{work.id}: {work.work_type_name}
      </h2>

      <div style={{ display: "grid", gridTemplateColumns: "1.4fr 1fr", gap: 18 }}>
        <div>
          <div className="panel">
            <h3>Карточка работы</h3>
            <table>
              <tbody>
                <tr>
                  <th style={{ width: 200 }}>Оборудование</th>
                  <td>
                    {work.instance_label} — {work.model_name}
                  </td>
                </tr>
                <tr>
                  <th>Категория</th>
                  <td>{work.category_display}</td>
                </tr>
                <tr>
                  <th>План</th>
                  <td>{work.plan_name ?? "внепланово"}</td>
                </tr>
                <tr>
                  <th>Плановые даты</th>
                  <td>
                    {formatDate(work.planned_start)} — {formatDate(work.planned_end)}
                    {work.is_overdue && (
                      <span className="chip chip-danger" style={{ marginLeft: 8 }}>
                        просрочено
                      </span>
                    )}
                  </td>
                </tr>
                <tr>
                  <th>Фактические даты</th>
                  <td>
                    {formatDateTime(work.actual_start)} — {formatDateTime(work.actual_end)}
                  </td>
                </tr>
                <tr>
                  <th>Описание</th>
                  <td>{work.description || "—"}</td>
                </tr>
                <tr>
                  <th>Исполнители и проверяющие</th>
                  <td>
                    {work.assignments.length === 0 && "—"}
                    {work.assignments.map((assignment: Assignment) => (
                      <div key={assignment.id}>
                        {assignment.employee_name} — {assignment.role_display}
                      </div>
                    ))}
                  </td>
                </tr>
              </tbody>
            </table>
            <div className="actions" style={{ marginTop: 14 }}>
              <button onClick={() => setShowExecution(true)}>Внести факт выполнения</button>
              <button onClick={() => setShowDiagnosis(true)}>Зарегистрировать диагностику</button>
            </div>
          </div>

          <div className="panel">
            <h3>Фактический расход по работе</h3>
            <p className="hint" style={{ marginTop: 0 }}>
              Списывается автоматически из нормативной позиции регламента при закрытии факта
              выполнения. Для работ без привязки к регламенту списание недоступно.
            </p>
            {work.material_consumptions.length === 0 && work.labor_consumptions.length === 0 ? (
              <p className="hint">Расход ещё не списан.</p>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
                <div>
                  <h4 style={{ marginTop: 0 }}>Материалы</h4>
                  {work.material_consumptions.length === 0 && <p className="hint">—</p>}
                  <ul>
                    {work.material_consumptions.map((row) => (
                      <li key={row.id}>
                        {row.material_name}: {Number(row.quantity)} {row.unit_symbol}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h4 style={{ marginTop: 0 }}>Трудозатраты</h4>
                  {work.labor_consumptions.length === 0 && <p className="hint">—</p>}
                  <ul>
                    {work.labor_consumptions.map((row) => (
                      <li key={row.id}>
                        {row.employee_name}: {Number(row.labor_hours)} ч
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            )}
            <div className="actions" style={{ marginTop: 10 }}>
              <button
                onClick={async () => {
                  try {
                    await api.post(`/works/${work.id}/write-off/`);
                    load();
                  } catch (err) {
                    setError(errorMessage(err));
                  }
                }}
              >
                Списать по регламенту
              </button>
            </div>
          </div>

          <div className="panel">
            <h3>Результаты диагностики</h3>
            {diagnoses.length === 0 && <p className="hint">Диагностика не проводилась.</p>}
            {diagnoses.map((diagnosis) => (
              <div key={diagnosis.id} style={{ marginBottom: 14 }}>
                <div className="hint">
                  {formatDateTime(diagnosis.diagnosis_date)} · {diagnosis.employee_name ?? "—"}
                </div>
                {diagnosis.conclusion && <div>{diagnosis.conclusion}</div>}
                {diagnosis.measurements.length > 0 && (
                  <table>
                    <thead>
                      <tr>
                        <th>Параметр</th>
                        <th>Значение</th>
                        <th>Норма</th>
                      </tr>
                    </thead>
                    <tbody>
                      {diagnosis.measurements.map((measurement) => (
                        <tr key={measurement.id}>
                          <td>{measurement.parameter_name}</td>
                          <td>
                            {measurement.measured_text || measurement.measured_value}{" "}
                            {measurement.unit_symbol}
                          </td>
                          <td>
                            {measurement.is_within_norm === null
                              ? "—"
                              : measurement.is_within_norm
                                ? "в норме"
                                : "отклонение"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            ))}
          </div>
        </div>

        <div>
          <div className="panel">
            <h3>Управление состоянием</h3>
            <p className="hint" style={{ marginTop: 0 }}>
              Кнопки сформированы по схеме состояний из базы данных.
            </p>
            <StateControls
              resource="works"
              objectId={work.id}
              currentState={work.state_info}
              onChanged={() => {
                setHistoryKey((value) => value + 1);
                load();
              }}
            />
          </div>

          <div className="panel">
            <h3>История переходов</h3>
            <StateHistory resource="works" objectId={work.id} refreshKey={historyKey} />
          </div>
        </div>
      </div>

      {showExecution && work && (
        <ExecutionModal work={work} onClose={() => setShowExecution(false)} onSaved={() => { setShowExecution(false); load(); }} />
      )}
      {showDiagnosis && work && (
        <DiagnosisModal work={work} onClose={() => setShowDiagnosis(false)} onSaved={() => { setShowDiagnosis(false); load(); }} />
      )}
    </div>
  );
}

function ExecutionModal({
  work,
  onClose,
  onSaved,
}: {
  work: MaintenanceWork;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [form, setForm] = useState({
    actual_start: work.actual_start ? work.actual_start.slice(0, 16) : "",
    actual_end: work.actual_end ? work.actual_end.slice(0, 16) : "",
    description: work.description,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post(`/works/${work.id}/register-execution/`, {
        actual_start: form.actual_start || undefined,
        actual_end: form.actual_end || undefined,
        description: form.description,
      });
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Факт выполнения работы"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy} onClick={submit}>
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Фактическое начало</label>
        <input
          type="datetime-local"
          value={form.actual_start}
          onChange={(event) => setForm({ ...form, actual_start: event.target.value })}
        />
      </div>
      <div className="field">
        <label>Фактическое окончание</label>
        <input
          type="datetime-local"
          value={form.actual_end}
          onChange={(event) => setForm({ ...form, actual_end: event.target.value })}
        />
      </div>
      <div className="field">
        <label>Результаты выполнения</label>
        <textarea
          rows={3}
          value={form.description}
          onChange={(event) => setForm({ ...form, description: event.target.value })}
        />
      </div>
      <p className="hint">
        Перевод в завершающее состояние выполняется отдельно — кнопкой перехода, если роль
        позволяет.
      </p>
    </Modal>
  );
}

function DiagnosisModal({
  work,
  onClose,
  onSaved,
}: {
  work: MaintenanceWork;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [parameters, setParameters] = useState<ModelParameter[]>([]);
  const [values, setValues] = useState<Record<number, string>>({});
  const [conclusion, setConclusion] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .get<{ id: number; model: number }>(`/equipment-instances/${work.instance}/`)
      .then(({ data }) =>
        fetchList<ModelParameter>("/model-parameters/", { model: data.model }).then(setParameters),
      )
      .catch((err) => setError(errorMessage(err)));
  }, [work]);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post(`/works/${work.id}/register-diagnosis/`, {
        conclusion,
        measurements: parameters
          .filter((parameter) => values[parameter.id] !== undefined && values[parameter.id] !== "")
          .map((parameter) => ({
            model_parameter: parameter.id,
            measured_value: parameter.data_type === "NUMERIC" ? values[parameter.id] : null,
            measured_text: parameter.data_type === "NUMERIC" ? "" : values[parameter.id],
          })),
      });
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Регистрация результатов диагностики"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || parameters.length === 0} onClick={submit}>
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      {parameters.length === 0 && (
        <p className="hint">Для модели оборудования не настроены контролируемые параметры.</p>
      )}
      {parameters.map((parameter) => (
        <div className="field" key={parameter.id}>
          <label>
            {parameter.parameter_name} {parameter.unit_symbol && `(${parameter.unit_symbol})`}
            {parameter.restrictions[0] &&
              ` — норма: ${
                parameter.restrictions[0].allowed_value ||
                `[${parameter.restrictions[0].min_value ?? "−∞"}; ${parameter.restrictions[0].max_value ?? "+∞"}]`
              }`}
          </label>
          <input
            value={values[parameter.id] ?? ""}
            onChange={(event) => setValues({ ...values, [parameter.id]: event.target.value })}
          />
        </div>
      ))}
      <div className="field">
        <label>Заключение</label>
        <textarea rows={3} value={conclusion} onChange={(event) => setConclusion(event.target.value)} />
      </div>
    </Modal>
  );
}
