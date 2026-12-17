import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { errorMessage } from "../api";
import { useAuth } from "../auth";
import { Modal } from "../components";
import { ThemeToggle } from "./Layout";

const DEMO_ACCOUNTS = [
  {
    login: "admin",
    role: "Системный администратор",
    description: "Пользователи, роли, полный доступ",
  },
  {
    login: "normative",
    role: "Специалист по нормативным данным ТОР",
    description: "Регламенты, справочники, схемы состояний",
  },
  {
    login: "equipment",
    role: "Специалист по эксплуатации",
    description: "Модели и экземпляры оборудования",
  },
  {
    login: "tor",
    role: "Специалист по ТОР",
    description: "Планы, работы, диагностика, неисправности",
  },
  {
    login: "manager",
    role: "Руководитель подразделения",
    description: "Утверждение работ, отчётность",
  },
];

const DEMO_PASSWORD = "demo12345";

export function LoginPage() {
  const { me, loading, signIn } = useAuth();
  const navigate = useNavigate();
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [showDemo, setShowDemo] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await signIn(login, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(errorMessage(err) || "Не удалось войти");
    } finally {
      setBusy(false);
    }
  };

  if (!loading && me) return <Navigate to="/" replace />;

  const useAccount = (value: string) => {
    setLogin(value);
    setPassword(DEMO_PASSWORD);
    setShowDemo(false);
    setError("");
  };

  return (
    <div className="login-page">
      <div style={{ position: "fixed", top: 20, right: 22, zIndex: 2 }}>
        <ThemeToggle />
      </div>

      <form className="login-card" onSubmit={submit}>
        <div className="login-logo">
          <div className="brand-mark">Т</div>
          <div>
            <h2>ИС ТОР</h2>
            <p className="login-sub">Техническое обслуживание и ремонт</p>
          </div>
        </div>

        {error && <div className="error">{error}</div>}

        <div className="field">
          <label htmlFor="login">Логин</label>
          <input
            id="login"
            value={login}
            onChange={(event) => setLogin(event.target.value)}
            autoComplete="username"
            autoFocus
            required
          />
        </div>
        <div className="field">
          <label htmlFor="password">Пароль</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            autoComplete="current-password"
            required
          />
        </div>

        <button className="primary" style={{ width: "100%" }} disabled={busy}>
          {busy ? "Вход…" : "Войти"}
        </button>

        <div className="login-footer">
          <span>Курсовая работа · ИС ТОР</span>
          <span>v1.0</span>
        </div>
      </form>

      <button
        type="button"
        className="help-fab"
        title="Демонстрационные учётные записи"
        aria-label="Показать демонстрационные учётные записи"
        onClick={() => setShowDemo(true)}
      >
        ?
      </button>

      {showDemo && (
        <Modal
          title="Демонстрационные учётные записи"
          onClose={() => setShowDemo(false)}
          footer={<button onClick={() => setShowDemo(false)}>Закрыть</button>}
        >
          <p className="hint" style={{ marginTop: 0 }}>
            Пароль у всех записей: <code>{DEMO_PASSWORD}</code>. Нажмите на запись,
            чтобы подставить её в форму входа.
          </p>
          {DEMO_ACCOUNTS.map((account) => (
            <button
              key={account.login}
              type="button"
              className="credential-card"
              style={{ width: "100%", textAlign: "left", cursor: "pointer" }}
              onClick={() => useAccount(account.login)}
            >
              <div className="cred-role">{account.role}</div>
              <div className="cred-row">
                <span className="cred-login">{account.login}</span>
                <span className="cred-desc">{account.description}</span>
              </div>
            </button>
          ))}
        </Modal>
      )}
    </div>
  );
}
