import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, errorMessage } from "../api";
import { StateBadge, formatDateTime } from "../components";
import type { SummaryReport } from "../types";

export function DashboardPage() {
  const [report, setReport] = useState<SummaryReport | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get<SummaryReport>("/reports/summary/")
      .then(({ data }) => setReport(data))
      .catch((err) => setError(errorMessage(err)));
  }, []);

  return (
    <div>
      <h2>Сводка по обслуживанию</h2>
      {error && <div className="error">{error}</div>}
      {report && (
        <>
          <div className="cards" style={{ marginBottom: 18 }}>
            <div className="card">
              <div className="value">{report.total_works}</div>
              <div className="label">Всего работ</div>
            </div>
            <div className="card">
              <div className="value">{report.completed_works}</div>
              <div className="label">Завершено</div>
            </div>
            <div className="card">
              <div className={report.overdue_works ? "value text-danger" : "value"}>
                {report.overdue_works}
              </div>
              <div className="label">Просрочено</div>
            </div>
            <div className="card">
              <div className="value">{report.open_faults}</div>
              <div className="label">Открытых неисправностей</div>
            </div>
            <div className="card">
              <div className="value">{report.completion_rate}%</div>
              <div className="label">Доля завершённых</div>
            </div>
          </div>

          <div className="panel">
            <h3>Работы по состояниям</h3>
            <table>
              <thead>
                <tr>
                  <th>Состояние</th>
                  <th>Количество</th>
                </tr>
              </thead>
              <tbody>
                {report.works_by_state.map((row) => (
                  <tr key={row.state__code}>
                    <td>
                      <StateBadge name={row.state__name} color={row.state__color} />
                    </td>
                    <td>{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <h3>Последние переходы состояний</h3>
            <table>
              <thead>
                <tr>
                  <th>Объект</th>
                  <th>Переход</th>
                  <th>Пользователь</th>
                  <th>Дата</th>
                </tr>
              </thead>
              <tbody>
                {report.recent_transitions.map((row, index) => (
                  <tr key={index}>
                    <td>
                      {row.entity_type === "WORK" ? (
                        <Link to={`/works/${row.object_id}`}>Работа #{row.object_id}</Link>
                      ) : (
                        `${row.entity_type} #${row.object_id}`
                      )}
                    </td>
                    <td>
                      {row.from_state__name ?? "—"} →{" "}
                      <StateBadge name={row.to_state__name} color={row.to_state__color} />
                    </td>
                    <td>{row.user__login ?? "система"}</td>
                    <td>{formatDateTime(row.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="panel">
            <div className="page-head" style={{ marginBottom: 8 }}>
              <div>
                <h3 style={{ marginBottom: 4 }}>Расход материалов и трудозатраты</h3>
                <p className="hint" style={{ margin: 0 }}>
                  Сводятся из фактического списания: при закрытии факта выполнения работ
                  система переносит нормативную потребность позиции регламента
                  (материалы и трудоёмкость) в фактический расход.
                </p>
              </div>
              <div className="chip" style={{ alignSelf: "center" }}>
                работ со списанием: {report.written_off_works}
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 18 }}>
              <div>
                <h4 style={{ marginTop: 0 }}>Итого по материалам</h4>
                {report.materials_consumption.length === 0 && (
                  <p className="hint">
                    Нет данных — ни по одной работе ещё не зарегистрирован факт выполнения
                    с привязкой к регламенту.
                  </p>
                )}
                {report.materials_consumption.length > 0 && (
                  <table>
                    <thead>
                      <tr>
                        <th>Материал</th>
                        <th>Количество</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.materials_consumption.map((row) => (
                        <tr key={row.material__name}>
                          <td>{row.material__name}</td>
                          <td>
                            {Number(row.total)} {row.material__unit__symbol}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
              <div>
                <h4 style={{ marginTop: 0 }}>Итого по трудозатратам</h4>
                {report.labor_consumption.length === 0 && (
                  <p className="hint">
                    Нет данных — трудозатраты списываются на исполнителя работы.
                  </p>
                )}
                {report.labor_consumption.length > 0 && (
                  <table>
                    <thead>
                      <tr>
                        <th>Исполнитель</th>
                        <th>Часы</th>
                      </tr>
                    </thead>
                    <tbody>
                      {report.labor_consumption.map((row) => (
                        <tr key={row.employee__full_name}>
                          <td>{row.employee__full_name}</td>
                          <td>{Number(row.total)} ч</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                )}
              </div>
            </div>

            {(report.materials_by_work.length > 0 || report.labor_by_work.length > 0) && (
              <>
                <h4>Расшифровка по работам</h4>
                <table>
                  <thead>
                    <tr>
                      <th>Работа</th>
                      <th>Списание</th>
                      <th>Кто / что</th>
                      <th>Количество</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.materials_by_work.map((row, index) => (
                      <tr key={`mat-${index}`}>
                        <td>
                          <Link to={`/works/${row.work_id}`}>
                            #{row.work_id} · {row.work__work_type__name}
                          </Link>
                        </td>
                        <td>материал</td>
                        <td>{row.material__name}</td>
                        <td>
                          {Number(row.quantity)} {row.material__unit__symbol}
                        </td>
                      </tr>
                    ))}
                    {report.labor_by_work.map((row, index) => (
                      <tr key={`lab-${index}`}>
                        <td>
                          <Link to={`/works/${row.work_id}`}>
                            #{row.work_id} · {row.work__work_type__name}
                          </Link>
                        </td>
                        <td>трудозатраты</td>
                        <td>{row.employee__full_name}</td>
                        <td>{Number(row.labor_hours)} ч</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </>
            )}
          </div>
        </>
      )}
    </div>
  );
}
