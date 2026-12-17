import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage, fetchList } from "../api";
import { Modal, StateBadge, formatDate } from "../components";
import { StateControls, StateHistory } from "../StateControls";
import { useAuth } from "../auth";
import type {
  DetectedFault,
  Diagnosis,
  EquipmentInstance,
  EquipmentModel,
  MaintenancePlan,
  Regulation,
} from "../types";

export function PlansPage() {
  const { can } = useAuth();
  const [plans, setPlans] = useState<MaintenancePlan[]>([]);
  const [error, setError] = useState("");
  const [active, setActive] = useState<MaintenancePlan | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [historyKey, setHistoryKey] = useState(0);

  const load = useCallback(() => {
    fetchList<MaintenancePlan>("/plans/")
      .then(setPlans)
      .catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(load, [load]);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Планы ТОР</h2>
        {can("manage_works") && (
          <button className="primary" onClick={() => setShowCreate(true)}>
            + Создать план
          </button>
        )}
      </div>
      {error && <div className="error">{error}</div>}
      <table>
        <thead>
          <tr>
            <th>Наименование</th>
            <th>Период</th>
            <th>Работ</th>
            <th>Состояние</th>
            <th>Создал</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {plans.map((plan) => (
            <tr key={plan.id}>
              <td>{plan.name}</td>
              <td>
                {formatDate(plan.period_start)} — {formatDate(plan.period_end)}
              </td>
              <td>{plan.works_count}</td>
              <td>
                <StateBadge name={plan.state_info.name} color={plan.state_info.color} />
              </td>
              <td>{plan.created_by_name ?? "—"}</td>
              <td>
                <button onClick={() => setActive(plan)}>Состояние и история</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {active && (
        <Modal title={`План «${active.name}»`} onClose={() => setActive(null)}>
          <h4>Смена состояния</h4>
          <StateControls
            resource="plans"
            objectId={active.id}
            currentState={active.state_info}
            onChanged={() => {
              load();
              setHistoryKey((value) => value + 1);
              api.get<MaintenancePlan>(`/plans/${active.id}/`).then(({ data }) => setActive(data));
            }}
          />
          <h4>История переходов</h4>
          <StateHistory resource="plans" objectId={active.id} refreshKey={historyKey} />
        </Modal>
      )}

      {showCreate && (
        <PlanCreateModal
          onClose={() => setShowCreate(false)}
          onSaved={() => {
            setShowCreate(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function PlanCreateModal({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ name: "", period_start: "", period_end: "", description: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/plans/", form);
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Новый план ТОР"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.name} onClick={submit}>
            Создать
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Наименование</label>
        <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
      </div>
      <div className="row">
        <div className="field">
          <label>Начало периода</label>
          <input
            type="date"
            value={form.period_start}
            onChange={(event) => setForm({ ...form, period_start: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Окончание периода</label>
          <input
            type="date"
            value={form.period_end}
            onChange={(event) => setForm({ ...form, period_end: event.target.value })}
          />
        </div>
      </div>
      <div className="field">
        <label>Описание</label>
        <textarea
          rows={3}
          value={form.description}
          onChange={(event) => setForm({ ...form, description: event.target.value })}
        />
      </div>
    </Modal>
  );
}

export function EquipmentPage() {
  const { can } = useAuth();
  const [models, setModels] = useState<EquipmentModel[]>([]);
  const [instances, setInstances] = useState<EquipmentInstance[]>([]);
  const [selected, setSelected] = useState<EquipmentInstance | null>(null);
  const [error, setError] = useState("");
  const [showModel, setShowModel] = useState(false);
  const [showInstance, setShowInstance] = useState(false);

  const load = useCallback(() => {
    Promise.all([
      fetchList<EquipmentModel>("/equipment-models/"),
      fetchList<EquipmentInstance>("/equipment-instances/"),
    ])
      .then(([modelsData, instancesData]) => {
        setModels(modelsData);
        setInstances(instancesData);
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(load, [load]);

  return (
    <div>
      <h2>Оборудование</h2>
      {error && <div className="error">{error}</div>}

      <div className="panel">
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <h3>Модели оборудования</h3>
          {can("edit_equipment") && (
            <button className="primary" onClick={() => setShowModel(true)}>
              + Модель
            </button>
          )}
        </div>
        <table>
          <thead>
            <tr>
              <th>Наименование</th>
              <th>Обозначение</th>
              <th>Изготовитель</th>
              <th>Экземпляров</th>
            </tr>
          </thead>
          <tbody>
            {models.map((model) => (
              <tr key={model.id}>
                <td>{model.name}</td>
                <td>
                  <code>{model.designation}</code>
                </td>
                <td>{model.manufacturer_name ?? "—"}</td>
                <td>{instances.filter((instance) => instance.model === model.id).length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <h3>Экземпляры оборудования</h3>
          {can("edit_equipment") && (
            <button className="primary" onClick={() => setShowInstance(true)}>
              + Экземпляр
            </button>
          )}
        </div>
        <table>
          <thead>
            <tr>
              <th>Инв. номер</th>
              <th>Заводской номер</th>
              <th>Модель</th>
              <th>Подразделение</th>
              <th>Место установки</th>
              <th>Ввод в эксплуатацию</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {instances.map((instance) => (
              <tr key={instance.id}>
                <td>
                  <b>{instance.inventory_number}</b>
                </td>
                <td>{instance.serial_number ?? "—"}</td>
                <td>{instance.model_name}</td>
                <td>{instance.department_name ?? "—"}</td>
                <td>{instance.location || "—"}</td>
                <td>{formatDate(instance.commissioning_date)}</td>
                <td>
                  <button onClick={() => setSelected(instance)}>Карточка</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && <EquipmentCard instance={selected} onClose={() => setSelected(null)} />}

      {showModel && (
        <ModelCreateModal
          onClose={() => setShowModel(false)}
          onSaved={() => {
            setShowModel(false);
            load();
          }}
        />
      )}

      {showInstance && (
        <InstanceCreateModal
          models={models}
          onClose={() => setShowInstance(false)}
          onSaved={() => {
            setShowInstance(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function ModelCreateModal({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ name: "", designation: "", description: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/equipment-models/", form);
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Новая модель оборудования"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.designation} onClick={submit}>
            Создать
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Наименование</label>
        <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
      </div>
      <div className="field">
        <label>Обозначение</label>
        <input
          value={form.designation}
          onChange={(event) => setForm({ ...form, designation: event.target.value })}
        />
      </div>
      <div className="field">
        <label>Описание</label>
        <textarea
          rows={3}
          value={form.description}
          onChange={(event) => setForm({ ...form, description: event.target.value })}
        />
      </div>
    </Modal>
  );
}

function InstanceCreateModal({
  models,
  onClose,
  onSaved,
}: {
  models: EquipmentModel[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const [form, setForm] = useState({
    model: models[0]?.id ?? "",
    serial_number: "",
    inventory_number: "",
    commissioning_date: "",
    location: "",
    operating_condition: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/equipment-instances/", {
        ...form,
        commissioning_date: form.commissioning_date || null,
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
      title="Регистрация экземпляра оборудования"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.inventory_number} onClick={submit}>
            Зарегистрировать
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Модель</label>
        <select
          value={form.model}
          onChange={(event) => setForm({ ...form, model: Number(event.target.value) as never })}
        >
          {models.map((model) => (
            <option key={model.id} value={model.id}>
              {model.name}
            </option>
          ))}
        </select>
      </div>
      <div className="row">
        <div className="field">
          <label>Заводской номер</label>
          <input
            value={form.serial_number}
            onChange={(event) => setForm({ ...form, serial_number: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Инвентарный номер</label>
          <input
            value={form.inventory_number}
            onChange={(event) => setForm({ ...form, inventory_number: event.target.value })}
          />
        </div>
      </div>
      <div className="row">
        <div className="field">
          <label>Дата ввода в эксплуатацию</label>
          <input
            type="date"
            value={form.commissioning_date}
            onChange={(event) => setForm({ ...form, commissioning_date: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Место установки</label>
          <input
            value={form.location}
            onChange={(event) => setForm({ ...form, location: event.target.value })}
          />
        </div>
      </div>
      <div className="field">
        <label>Условия эксплуатации</label>
        <input
          value={form.operating_condition}
          onChange={(event) => setForm({ ...form, operating_condition: event.target.value })}
        />
      </div>
    </Modal>
  );
}

interface EquipmentHistoryWork {
  id: number;
  work_type: string;
  category: string;
  planned_start: string | null;
  state: string;
  state_color: string;
}

interface EquipmentHistoryFault {
  id: number;
  fault_type: string | null;
  detection_date: string;
  description: string;
  state: string;
  state_color: string;
}

function EquipmentCard({ instance, onClose }: { instance: EquipmentInstance; onClose: () => void }) {
  const [works, setWorks] = useState<EquipmentHistoryWork[]>([]);
  const [faults, setFaults] = useState<EquipmentHistoryFault[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get(`/reports/equipment/${instance.id}/history/`)
      .then(({ data }) => {
        setWorks(data.works);
        setFaults(data.faults);
      })
      .catch((err) => setError(errorMessage(err)));
  }, [instance.id]);

  return (
    <Modal title={`Экземпляр ${instance.inventory_number}`} onClose={onClose}>
      {error && <div className="error">{error}</div>}
      <p className="hint">
        {instance.model_name} · {instance.department_name ?? "подразделение не указано"} ·{" "}
        {instance.location}
      </p>
      <h4>История работ</h4>
      {works.length === 0 && <p className="hint">Работы не зарегистрированы.</p>}
      <table>
        <tbody>
          {works.map((work) => (
            <tr key={work.id}>
              <td>
                <Link to={`/works/${work.id}`}>{work.work_type}</Link>
                <div className="hint">{work.category}</div>
              </td>
              <td>
                <StateBadge name={work.state} color={work.state_color} />
              </td>
              <td>{formatDate(work.planned_start)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <h4>Неисправности</h4>
      {faults.length === 0 && <p className="hint">Неисправностей не зарегистрировано.</p>}
      {faults.map((fault) => (
        <div key={fault.id} style={{ marginBottom: 8 }}>
          <StateBadge name={fault.state} color={fault.state_color} /> {fault.description}
          <span className="hint"> · {formatDate(fault.detection_date)}</span>
        </div>
      ))}
    </Modal>
  );
}

export function RegulationsPage() {
  const [regulations, setRegulations] = useState<Regulation[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchList<Regulation>("/regulations/")
      .then(setRegulations)
      .catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <div>
      <h2>Регламенты ТОР</h2>
      {error && <div className="error">{error}</div>}
      {regulations.map((regulation) => (
        <div className="panel" key={regulation.id}>
          <h3>
            {regulation.name} <span className="hint">v{regulation.version}</span>
          </h3>
          <p className="hint">
            Модель: {regulation.model_name} ({regulation.model_designation})
          </p>
          <table>
            <thead>
              <tr>
                <th>№</th>
                <th>Операция</th>
                <th>Периодичность</th>
                <th>Описание</th>
                <th>Материалы</th>
                <th>Трудоёмкость</th>
              </tr>
            </thead>
            <tbody>
              {regulation.positions.map((position) => (
                <tr key={position.id}>
                  <td>{position.sequence_number}</td>
                  <td>{position.work_type_name}</td>
                  <td>
                    {position.interval_value
                      ? `${position.interval_value} ${position.interval_unit}`
                      : "—"}
                  </td>
                  <td>{position.description}</td>
                  <td>
                    {position.required_materials.map((material) => (
                      <div key={material.id}>
                        {material.material_name} × {material.quantity} {material.unit_symbol}
                      </div>
                    ))}
                    {position.required_materials.length === 0 && "—"}
                  </td>
                  <td>
                    {position.required_labors.map((labor) => (
                      <div key={labor.id}>
                        {labor.labor_name}: {labor.labor_intensity} ч
                      </div>
                    ))}
                    {position.required_labors.length === 0 && "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}

export function FaultsPage() {
  const { can } = useAuth();
  const [faults, setFaults] = useState<DetectedFault[]>([]);
  const [error, setError] = useState("");
  const [active, setActive] = useState<DetectedFault | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [instances, setInstances] = useState<EquipmentInstance[]>([]);
  const [historyKey, setHistoryKey] = useState(0);

  const load = useCallback(() => {
    fetchList<DetectedFault>("/faults/")
      .then(setFaults)
      .catch((err) => setError(errorMessage(err)));
    fetchList<EquipmentInstance>("/equipment-instances/").then(setInstances).catch(() => undefined);
  }, []);

  useEffect(load, [load]);

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Неисправности</h2>
        {can("manage_works") && (
          <button className="primary" onClick={() => setShowCreate(true)}>
            + Зарегистрировать
          </button>
        )}
      </div>
      {error && <div className="error">{error}</div>}
      <table>
        <thead>
          <tr>
            <th>Оборудование</th>
            <th>Тип</th>
            <th>Описание</th>
            <th>Обнаружена</th>
            <th>Состояние</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {faults.map((fault) => (
            <tr key={fault.id}>
              <td>{fault.instance_label}</td>
              <td>{fault.fault_type_name ?? "—"}</td>
              <td>{fault.description}</td>
              <td>{formatDate(fault.detection_date)}</td>
              <td>
                <StateBadge name={fault.state_info.name} color={fault.state_info.color} />
              </td>
              <td>
                <button onClick={() => setActive(fault)}>Состояние</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {active && (
        <Modal title="Неисправность" onClose={() => setActive(null)}>
          <p>{active.description}</p>
          <StateControls
            resource="faults"
            objectId={active.id}
            currentState={active.state_info}
            onChanged={() => {
              load();
              setHistoryKey((value) => value + 1);
              api.get<DetectedFault>(`/faults/${active.id}/`).then(({ data }) => setActive(data));
            }}
          />
          <h4>История</h4>
          <StateHistory resource="faults" objectId={active.id} refreshKey={historyKey} />
        </Modal>
      )}

      {showCreate && (
        <FaultCreateModal
          instances={instances}
          onClose={() => setShowCreate(false)}
          onSaved={() => {
            setShowCreate(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function FaultCreateModal({
  instances,
  onClose,
  onSaved,
}: {
  instances: EquipmentInstance[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const [types, setTypes] = useState<{ id: number; name: string }[]>([]);
  const [form, setForm] = useState({
    instance: instances[0]?.id ?? "",
    fault_type: "",
    description: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchList<{ id: number; name: string }>("/fault-types/")
      .then((data) => {
        setTypes(data);
        if (data.length) setForm((prev) => ({ ...prev, fault_type: data[0].id as never }));
      })
      .catch(() => undefined);
  }, []);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/faults/", form);
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Регистрация неисправности"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.description} onClick={submit}>
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Оборудование</label>
        <select
          value={form.instance}
          onChange={(event) => setForm({ ...form, instance: Number(event.target.value) as never })}
        >
          {instances.map((instance) => (
            <option key={instance.id} value={instance.id}>
              {instance.inventory_number} — {instance.model_name}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Тип неисправности</label>
        <select
          value={form.fault_type}
          onChange={(event) => setForm({ ...form, fault_type: Number(event.target.value) as never })}
        >
          {types.map((type) => (
            <option key={type.id} value={type.id}>
              {type.name}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Описание</label>
        <textarea
          rows={3}
          value={form.description}
          onChange={(event) => setForm({ ...form, description: event.target.value })}
        />
      </div>
    </Modal>
  );
}

export function ReportsPage() {
  const [report, setReport] = useState<Awaited<ReturnType<typeof loadReport>> | null>(null);
  const [error, setError] = useState("");
  const [diagnoses, setDiagnoses] = useState<Diagnosis[]>([]);

  useEffect(() => {
    loadReport()
      .then(setReport)
      .catch((err) => setError(errorMessage(err)));
    fetchList<Diagnosis>("/diagnoses/")
      .then(setDiagnoses)
      .catch(() => undefined);
  }, []);

  return (
    <div>
      <h2>Отчётность и результаты диагностики</h2>
      {error && <div className="error">{error}</div>}
      {report && (
        <>
          <div className="cards" style={{ marginBottom: 18 }}>
            <div className="card">
              <div className="value">{report.total_works}</div>
              <div className="label">Работ всего</div>
            </div>
            <div className="card">
              <div className="value">{report.completion_rate}%</div>
              <div className="label">Выполнено</div>
            </div>
            <div className="card">
              <div className="value">{report.overdue_works}</div>
              <div className="label">Просрочено</div>
            </div>
            <div className="card">
              <div className="value">{report.equipment_total}</div>
              <div className="label">Единиц оборудования в работах</div>
            </div>
          </div>
        </>
      )}

      <div className="panel">
        <h3>Результаты контроля параметров</h3>
        {diagnoses.length === 0 && <p className="hint">Диагностика не проводилась.</p>}
        {diagnoses.map((diagnosis) => (
          <div key={diagnosis.id} style={{ marginBottom: 14 }}>
            <div className="hint">
              {diagnosis.instance_label} · {formatDate(diagnosis.diagnosis_date)}
            </div>
            {diagnosis.conclusion && <div>{diagnosis.conclusion}</div>}
            {diagnosis.measurements.length > 0 && (
              <table>
                <thead>
                  <tr>
                    <th>Параметр</th>
                    <th>Значение</th>
                    <th>Проверка</th>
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
  );
}

async function loadReport() {
  const { data } = await api.get("/reports/summary/");
  return data as import("../types").SummaryReport;
}
