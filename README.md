# ИС ТОР — информационная система технического обслуживания и ремонта

Курсовая работа по дисциплине «Модели объектов и процессов информационных систем»
(задача 3.2). Реализована информационная система учёта технического обслуживания и
ремонта серверного оборудования.

**Ключевая особенность:** состояния объектов (работ, планов, неисправностей) не
захардкожены в коде. Они хранятся в базе данных в виде схемы «состояния + переходы»
и редактируются через интерфейс пользователем с ролью администратора или специалиста
по нормативным данным ТОР. Новое состояние и переход начинают работать сразу, без
изменения и пересборки кода.

## Стек

| Слой | Технологии |
| --- | --- |
| Backend | Python 3.13, Django 6, Django REST Framework, SimpleJWT |
| БД | PostgreSQL 16 (Docker), PL/pgSQL-функция проверки ограничений |
| Frontend | React 19, TypeScript, Vite, React Router, axios |

## Быстрый старт (Docker)

Всё поднимается одной командой — база, backend и frontend:

```bash
docker compose up -d --build
```

| Что | Адрес |
| --- | --- |
| Интерфейс системы | <http://localhost:8080> |
| REST API | <http://localhost:8080/api/> |
| Админка Django | <http://localhost:8000/admin/> |
| PostgreSQL | `localhost:55432` (для подключения изнутри сети — `db:5432`) |

При первом старте контейнер `backend` сам ждёт готовности PostgreSQL, применяет
миграции и, если база пустая, выполняет `seed_demo` — учётные записи ниже уже существуют.
Повторный запуск данные не дублирует (`seed_demo --if-empty`).

Фронтенд собирается в статику и раздаётся nginx, который проксирует `/api` на
`backend:8000`, поэтому CORS и адреса не требуют настройки.

Полезные команды:

```bash
docker compose logs -f backend          # логи Django
docker compose exec backend python manage.py seed_demo   # пересоздать демо-данные
docker compose exec backend python manage.py test apps.workflow
docker compose down                     # остановить
docker compose down -v                  # остановить и удалить БД (данные пропадут)
```

Настройки (порты, пароли, `SEED_DEMO`) берутся из `.env`; образец — `.env.example`.

### Запуск без Docker (для разработки)

```bash
# 1. только база в докере
docker compose up -d db

# 2. backend
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # Linux/macOS
pip install -r backend/requirements.txt
python backend/manage.py migrate
python backend/manage.py seed_demo
python backend/manage.py runserver 8000

# 3. frontend
cd frontend
npm install
npm run dev
```

Интерфейс — <http://localhost:5173>, Vite проксирует `/api` на `127.0.0.1:8000`.

### Учётные записи

Пароль у всех: **demo12345**

В интерфейсе эти данные не выводятся на экран входа: в левом нижнем углу формы есть
кнопка **«?»** — она открывает модальное окно со списком демонстрационных учётных
записей. Клик по записи подставляет логин и пароль в форму.

| Логин | Роль | Что доступно |
| --- | --- | --- |
| `admin` | Системный администратор | пользователи и роли, всё остальное |
| `normative` | Специалист по нормативным данным ТОР | регламенты, схемы состояний, справочники |
| `equipment` | Специалист по эксплуатации | модели и экземпляры оборудования |
| `tor` | Специалист по ТОР | планы, работы, диагностика, неисправности |
| `manager` | Руководитель подразделения | утверждение/закрытие работ, отчётность |

### Темы оформления

Переключатель темы (☾ / ☀) находится в правом верхнем углу любой страницы и на экране
входа. Выбор сохраняется в `localStorage` и восстанавливается при следующем открытии.
Доступны светлая и тёмная темы; если выбор ещё не сделан, используется системная
настройка `prefers-color-scheme`.

### Откуда берётся «Расход материалов и трудозатраты»

Блок в сводке не вводится вручную. Источник данных:

1. В регламенте у позиции заданы **нормативные материалы** (`RequiredMaterial`) и
   **нормативная трудоёмкость** (`RequiredLabor`).
2. Работа ТОР ссылается на позицию регламента (`MaintenanceWork.position`).
3. При закрытии факта выполнения (`POST /api/works/{id}/register-execution/` с
   заполненным `actual_end`) или по кнопке «Списать по регламенту»
   (`POST /api/works/{id}/write-off/`) сервис `maintenance/services.py` переносит
   норматив в фактический расход: создаёт строки `WorkMaterialConsumption`
   и `WorkLaborConsumption`. Трудозатраты относятся на исполнителя работы.
4. Сводка агрегирует эти строки: итоги по материалам/исполнителям и расшифровку
   «какая работа сколько списала».

Операция идемпотентна — повторное списание обновляет количество, а не дублирует его.

## Как устроен механизм состояний

```
Workflow (схема, привязана к типу сущности: WORK / PLAN / FAULT)
   ├── WorkflowState      — состояние (код, имя, цвет, начальное, конечное)
   └── WorkflowTransition — ребро графа: from_state → to_state + allowed_roles (M2M)
                              │
                              └── WorkflowTransitionLog — журнал: кто, когда, комментарий
```

Модели `MaintenanceWork`, `MaintenancePlan`, `DetectedFault` ссылаются на
`WorkflowState` внешним ключом — вместо строкового `status` с `CHECK`, как было в
отчёте.

Проверки перехода сосредоточены в `backend/apps/workflow/services.py`:

1. объект находится в состоянии, из которого начинается переход;
2. переход активен и относится к той же схеме;
3. у пользователя есть хотя бы одна из `allowed_roles` (суперпользователь — всегда);
4. если `requires_comment` — комментарий обязателен;
5. смена состояния и запись в журнал выполняются в одной транзакции.

Фронтенд не содержит списка состояний: кнопки строятся по ответу
`GET /api/works/{id}/transitions/`, где для каждого перехода возвращается флаг
`allowed` и `denied_reason`.

### Основные эндпоинты

| Метод | URL | Назначение |
| --- | --- | --- |
| GET | `/api/works/{id}/transitions/` | доступные переходы с признаком прав |
| POST | `/api/works/{id}/transition/` | выполнить переход `{transition_id, comment}` |
| GET | `/api/works/{id}/history/` | журнал переходов объекта |
| GET | `/api/workflows/{id}/graph/` | узлы и рёбра схемы для визуализации |
| CRUD | `/api/workflow-states/` | состояния (администратор, спец. по НТД) |
| CRUD | `/api/workflow-transitions/` | переходы и их роли |
| GET | `/api/reports/summary/` | сводный отчёт (в т.ч. расход и трудозатраты) |
| GET | `/api/reports/equipment/{id}/history/` | история экземпляра оборудования |
| POST | `/api/works/{id}/register-execution/` | факт выполнения, при `actual_end` списывает норматив |
| POST | `/api/works/{id}/write-off/` | списать материалы и трудозатраты по регламенту |

Те же действия `transitions / transition / history` работают для планов
(`/api/plans/{id}/...`) и неисправностей (`/api/faults/{id}/...`) — механизм общий.

## Тесты

```bash
python backend/manage.py test apps.workflow
```

Покрыто 10 сценариев, в том числе:

- переход разрешённой ролью проходит, запрещённой — возвращает 403 `role_denied`;
- переход недоступен из текущего состояния (`state_changed`);
- обязательный комментарий (`comment_required`);
- **создание нового состояния и перехода через API и немедленный переход по нему**;
- запрет удаления используемого состояния и второго начального состояния;
- редактировать схему может только администратор / специалист по НТД.

## Структура проекта

```
backend/
  Dockerfile              образ Django (python:3.13-slim)
  docker-entrypoint.sh    ожидание БД → migrate → seed_demo → runserver
  config/                 настройки Django, маршруты
  apps/
    accounts/             SystemUser, UserRole, Employee, Department + JWT
    equipment/            Manufacturer, EquipmentModel, EquipmentInstance,
                          Parameter, ModelParameter, ParameterRestriction
    maintenance/          WorkType, Regulation, Plan, Work, Diagnosis,
                          DetectedFault, расход ресурсов
    workflow/             Workflow, WorkflowState, WorkflowTransition,
                          WorkflowTransitionLog, services.py, тесты, seed_demo
    reports/              сводка и история оборудования
frontend/
  Dockerfile              многоэтапная сборка: node (build) → nginx (раздача)
  nginx.conf              SPA-fallback и проксирование /api на backend
  src/
    api.ts                axios + JWT + автообновление токена
    auth.tsx              контекст пользователя, роли, права
    StateControls.tsx     кнопки переходов и таймлайн истории
    pages/                экраны системы
docker-compose.yml        db (PostgreSQL 16) + backend + frontend
```

### Как устроен docker-стек

| Контейнер | Образ | Порт | Роль |
| --- | --- | --- | --- |
| `moipis-db` | `postgres:16` | 55432 → 5432 | данные, healthcheck `pg_isready` |
| `moipis-backend` | `backend/Dockerfile` | 8000 | миграции, seed, Django API |
| `moipis-frontend` | `frontend/Dockerfile` | 8080 → 80 | статика React, прокси `/api` |

`backend` стартует только после того, как PostgreSQL станет `healthy`. Внутри сети
контейнеров база доступна как `db:5432`, с хоста — как `localhost:55432`.
`frontend` ходит в API по внутреннему имени `backend:8000`, поэтому браузеру не нужен
CORS: все запросы идут на тот же origin `localhost:8080`.

## Соответствие разделам отчёта

| Раздел документа | Реализация |
| --- | --- |
| 2.2–2.3 Роли и FR-01…FR-37 | `accounts`, permission-классы, меню по ролям, отчёты |
| 3.3 Логическая модель | модели Django с теми же сущностями и связями |
| 4.3 Физическая модель | миграции, PK/FK, `CHECK`-ограничения, индексы |
| 4.4 Хранимые процедуры | `check_parameter_value` (PL/pgSQL, миграция 0002), сервисный слой |
| 5 Пример для C2242AA | `manage.py seed_demo` |

Отличие от отчёта сделано осознанно и является сутью работы: поле `status`
(`PLANNED/COMPLETED`) заменено ссылкой на редактируемый справочник состояний.
