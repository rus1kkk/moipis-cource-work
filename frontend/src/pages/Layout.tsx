import { Navigate, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import { useTheme } from "../theme";

const NAV_GROUPS = [
  {
    title: "Обзор",
    links: [{ to: "/", label: "Сводка" }],
  },
  {
    title: "Обслуживание",
    links: [
      { to: "/works", label: "Работы ТОР" },
      { to: "/plans", label: "Планы ТОР" },
      { to: "/faults", label: "Неисправности" },
    ],
  },
  {
    title: "Нормативная база",
    links: [
      { to: "/equipment", label: "Оборудование" },
      { to: "/regulations", label: "Регламенты" },
    ],
  },
  {
    title: "Управление",
    links: [
      { to: "/reports", label: "Отчётность" },
      { to: "/workflows", label: "Конструктор состояний" },
      { to: "/users", label: "Пользователи" },
    ],
  },
];

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const next = theme === "dark" ? "светлая" : "тёмная";
  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={toggle}
      title={`Переключить на ${next} тему`}
      aria-label={`Переключить на ${next} тему`}
    >
      {theme === "dark" ? "☀" : "☾"}
    </button>
  );
}

export function Layout() {
  const { me, loading, signOut } = useAuth();
  const navigate = useNavigate();

  if (loading) {
    return (
      <div className="content">
        <p className="hint">Загрузка…</p>
      </div>
    );
  }
  if (!me) return <Navigate to="/login" replace />;

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">Т</div>
          <div>
            <h1>ИС ТОР</h1>
            <div className="subtitle">Техническое обслуживание и ремонт</div>
          </div>
        </div>

        {NAV_GROUPS.map((group) => (
          <div key={group.title}>
            <div className="nav-group">{group.title}</div>
            {group.links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.to === "/"}
                className={({ isActive }) => (isActive ? "active" : "")}
              >
                {link.label}
              </NavLink>
            ))}
          </div>
        ))}

        <div className="user-box">
          <div className="name">{me.employee_name ?? me.login}</div>
          <div className="roles">{me.roles.join(", ")}</div>
          <button
            type="button"
            className="logout"
            onClick={() => {
              signOut();
              navigate("/login");
            }}
          >
            Выйти
          </button>
        </div>
      </aside>

      <main className="content">
        <div className="top-bar">
          <ThemeToggle />
        </div>
        <Outlet />
      </main>
    </div>
  );
}
