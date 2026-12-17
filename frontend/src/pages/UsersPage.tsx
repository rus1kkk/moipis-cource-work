import { useCallback, useEffect, useState } from "react";
import { api, errorMessage, fetchList } from "../api";
import { Modal } from "../components";
import { useAuth } from "../auth";
import type { Role } from "../types";

interface UserRow {
  id: number;
  login: string;
  employee_name: string | null;
  display_name: string;
  is_active: boolean;
  roles: Role[];
  role_codes?: string[];
}

export function UsersPage() {
  const { can } = useAuth();
  const allowed = can("manage_users");
  const [users, setUsers] = useState<UserRow[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<UserRow | "new" | null>(null);

  const load = useCallback(() => {
    if (!allowed) return;
    fetchList<UserRow>("/users/")
      .then(setUsers)
      .catch((err) => setError(errorMessage(err)));
    fetchList<Role>("/roles/")
      .then(setRoles)
      .catch(() => undefined);
  }, [allowed]);

  useEffect(load, [load]);

  if (!allowed) {
    return (
      <div>
        <h2>Пользователи и роли</h2>
        <p className="hint">Раздел доступен системному администратору.</p>
      </div>
    );
  }

  const remove = async (user: UserRow) => {
    if (!confirm(`Удалить учётную запись «${user.login}»?`)) return;
    try {
      await api.delete(`/users/${user.id}/`);
      load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Пользователи и роли</h2>
        <button className="primary" onClick={() => setEditing("new")}>
          + Пользователь
        </button>
      </div>
      {error && <div className="error">{error}</div>}
      <table>
        <thead>
          <tr>
            <th>Логин</th>
            <th>Сотрудник</th>
            <th>Роли</th>
            <th>Активен</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {users.map((user) => (
            <tr key={user.id}>
              <td>{user.login}</td>
              <td>{user.employee_name ?? user.display_name ?? "—"}</td>
              <td>
                {user.roles.map((role) => (
                  <span className="chip" key={role.code}>
                    {role.name}
                  </span>
                ))}
              </td>
              <td>{user.is_active ? "да" : "нет"}</td>
              <td>
                <div className="actions">
                  <button onClick={() => setEditing(user)}>Изменить</button>
                  <button className="danger" onClick={() => remove(user)}>
                    Удалить
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {editing && (
        <UserFormModal
          user={editing}
          roles={roles}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            load();
          }}
        />
      )}
    </div>
  );
}

function UserFormModal({
  user,
  roles,
  onClose,
  onSaved,
}: {
  user: UserRow | "new";
  roles: Role[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const isNew = user === "new";
  const [form, setForm] = useState({
    login: isNew ? "" : user.login,
    password: "",
    is_active: isNew ? true : user.is_active,
  });
  const [roleCodes, setRoleCodes] = useState<string[]>(
    isNew ? [] : user.roles.map((role) => role.code),
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const toggleRole = (code: string) => {
    setRoleCodes((prev) => (prev.includes(code) ? prev.filter((item) => item !== code) : [...prev, code]));
  };

  const submit = async () => {
    setBusy(true);
    setError("");
    const payload = { ...form, role_codes: roleCodes };
    try {
      if (isNew) await api.post("/users/", payload);
      else await api.patch(`/users/${user.id}/`, payload);
      onSaved();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal
      title={isNew ? "Новая учётная запись" : "Изменение учётной записи"}
      onClose={onClose}
      footer={
        <>
          <button onClick={onClose}>Отмена</button>
          <button className="primary" disabled={busy || !form.login} onClick={submit}>
            Сохранить
          </button>
        </>
      }
    >
      {error && <div className="error">{error}</div>}
      <div className="field">
        <label>Логин</label>
        <input value={form.login} onChange={(event) => setForm({ ...form, login: event.target.value })} />
      </div>
      <div className="field">
        <label>{isNew ? "Пароль" : "Новый пароль (оставьте пустым, чтобы не менять)"}</label>
        <input
          type="password"
          value={form.password}
          onChange={(event) => setForm({ ...form, password: event.target.value })}
        />
      </div>
      <div className="field">
        <label>Роли</label>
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
      </div>
      <label style={{ display: "block", color: "inherit" }}>
        <input
          type="checkbox"
          style={{ width: "auto", marginRight: 6 }}
          checked={form.is_active}
          onChange={(event) => setForm({ ...form, is_active: event.target.checked })}
        />
        активна
      </label>
    </Modal>
  );
}
