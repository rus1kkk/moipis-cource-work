import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage, fetchList } from "../api";
import { Modal, StateBadge, formatDate } from "../components";
import { useAuth } from "../auth";
import type { EquipmentInstance, MaintenanceWork } from "../types";

export function WorksPage() {
  const { can } = useAuth();
  const [works, setWorks] = useState<MaintenanceWork[]>([]);
  const [instances, setInstances] = useState<EquipmentInstance[]>([]);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState<"all" | "active" | "done">("all");
  const [showCreate, setShowCreate] = useState(false);

  const load = useCallback(() => {
    Promise.all([
      fetchList<MaintenanceWork>("/works/"),
      fetchList<EquipmentInstance>("/equipment-instances/"),
    ])
      .then(([worksData, instancesData]) => {
        setWorks(worksData);
        setInstances(instancesData);
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  useEffect(load, [load]);

  const visible = works.filter((work) => {
    if (filter === "active") return !work.state_info.is_final;
    if (filter === "done") return work.state_info.is_final;
    return true;
  });

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Работы ТОР</h2>
        {can("manage_works") && (
          <button className="primary" onClick={() => setShowCreate(true)}>
            + Создать работу
          </button>
        )}
      </div>
      {error && <div className="error">{error}</div>}

      <div className="tabs">
        <button className={filter === "all" ? "active" : ""} onClick={() => setFilter("all")}>
          Все ({works.length})
        </button>
        <button
          className={filter === "active" ? "active" : ""}
          onClick={() => setFilter("active")}
        >
          В работе ({works.filter((w) => !w.state_info.is_final).length})
        </button>
        <button className={filter === "done" ? "active" : ""} onClick={() => setFilter("done")}>
          Завершённые ({works.filter((w) => w.state_info.is_final).length})
        </button>
      </div>

      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Вид работ</th>
            <th>Оборудование</th>
            <th>Категория</th>
            <th>Плановый срок</th>
            <th>Состояние</th>
            <th>Исполнитель</th>
          </tr>
        </thead>
        <tbody>
          {visible.map((work) => (
            <tr key={work.id}>
              <td>{work.id}</td>
              <td>
                <Link to={`/works/${work.id}`}>{work.work_type_name}</Link>
                {work.is_overdue && (
                  <span className="chip chip-danger" style={{ marginLeft: 6 }}>
                    просрочено
                  </span>
                )}
              </td>
              <td>{work.instance_label}</td>
              <td>{work.category_display}</td>
              <td>{formatDate(work.planned_end)}</td>
              <td>
                <StateBadge name={work.state_info.name} color={work.state_info.color} />
              </td>
              <td>
                {work.assignments
                  .filter((assignment) => assignment.assignment_role === "PERFORMER")
                  .map((assignment) => assignment.employee_name)
                  .join(", ") || "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {showCreate && (
        <CreateWorkModal
          instances={instances}
          onClose={() => setShowCreate(false)}
          onCreated={() => {
            setShowCreate(false);
            load();
          }}
        />
      )}
    </div>
  );
}

function CreateWorkModal({
  instances,
  onClose,
  onCreated,
}: {
  instances: EquipmentInstance[];
  onClose: () => void;
  onCreated: () => void;
}) {
  const [workTypes, setWorkTypes] = useState<{ id: number; name: string }[]>([]);
  const [form, setForm] = useState({
    instance: instances[0]?.id ?? "",
    work_type: "",
    work_category: "PLANNED",
    planned_start: "",
    planned_end: "",
    description: "",
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchList<{ id: number; name: string }>("/work-types/")
      .then((data) => {
        setWorkTypes(data);
        if (data.length) setForm((prev) => ({ ...prev, work_type: data[0].id as never }));
      })
      .catch((err) => setError(errorMessage(err)));
  }, []);

  const submit = async () => {
    setBusy(true);
    setError("");
    try {
      await api.post("/works/", form);
      onCreated();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title="Новая работа ТОР"
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy} onClick={submit}>
            Создать
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Экземпляр оборудования</label>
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
        <label>Вид работ</label>
        <select
          value={form.work_type}
          onChange={(event) => setForm({ ...form, work_type: Number(event.target.value) as never })}
        >
          {workTypes.map((type) => (
            <option key={type.id} value={type.id}>
              {type.name}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Категория</label>
        <select
          value={form.work_category}
          onChange={(event) => setForm({ ...form, work_category: event.target.value })}
        >
          <option value="PLANNED">Плановая</option>
          <option value="UNPLANNED">Внеплановая</option>
        </select>
      </div>
      <div className="row">
        <div className="field">
          <label>Плановое начало</label>
          <input
            type="date"
            value={form.planned_start}
            onChange={(event) => setForm({ ...form, planned_start: event.target.value })}
          />
        </div>
        <div className="field">
          <label>Плановое окончание</label>
          <input
            type="date"
            value={form.planned_end}
            onChange={(event) => setForm({ ...form, planned_end: event.target.value })}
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
      <p className="hint">
        Работа будет создана в начальном состоянии, настроенном в схеме состояний.
      </p>
    </Modal>
  );
}
