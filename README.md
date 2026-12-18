# HelpDesk Lite • лабораторная № 3

Сервис заявок техподдержки на FastAPI. [Задание](ASSIGNMENT.md) · [Сценарий защиты](DEFENSE.md) · [Правила обработки заявок](service.py)

## Запуск на Windows

Распакуйте архив и откройте папку с файлом starter.py в VS Code. Нужен Python 3.10 или новее. Запустите START.cmd. При первом запуске он создаст .venv и установит зависимости из интернета. Оставьте окно открытым и перейдите в [Swagger UI](http://127.0.0.1:8003/docs). Для интерфейса Swagger нужен доступ к CDN. Остановка — Ctrl+C.

Ручной запуск из PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn starter:app --port 8003
```

Проверки в отдельном терминале из той же папки

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m unittest -v
```

У каждого теста свой репозиторий. Демонстрационные данные сервера сохраняются до его перезапуска. Используйте один процесс.

## Контракт API

| Операция | Результат |
|---|---|
| POST /tickets | 201 и новый тикет |
| GET /tickets | 200 и страница с items, total, page, page_size |
| GET /tickets/{ticket_id} | 200 и один тикет |
| PATCH /tickets/{ticket_id} | 200 и обновлённый тикет |
| DELETE /tickets/{ticket_id} | 204 без тела |

При создании нужен title с текстом. description и assignee необязательны. Приоритет priority по умолчанию normal. Сервер задаёт id, created_at в UTC и status=open.

PATCH принимает description, assignee, priority и status. Пропущенные поля сохраняют значения. Явный null очищает только описание или исполнителя. Повтор текущего статуса оставляет его без изменений. Лишние поля отклоняются.

| Статус | Куда разрешён переход |
|---|---|
| open | in_progress |
| in_progress | open, resolved |
| resolved | in_progress, closed |
| closed | Переходов нет |

Список по умолчанию отсортирован по created_at от новых к старым. Параметры sort_by — created_at или priority, order — asc или desc. Приоритеты по возрастанию идут в порядке low, normal, high, urgent. При равенстве ключей используется id. Нумерация с 1, размер страницы 5, максимум 20. Вне диапазона items пуст, total всегда равен полному количеству заявок.

Ошибки содержат detail. Отсутствующий тикет даёт 404, запрещённый переход — 409 без изменения данных, неверный формат или параметры — 422.

## Структура

starter.py принимает HTTP-запросы и преобразует ошибки в ответы. schemas.py описывает данные и карту переходов. service.py проверяет бизнес-правила. repository.py хранит тикеты в памяти. settings.py задаёт размеры страниц. errors.py определяет исключения.
