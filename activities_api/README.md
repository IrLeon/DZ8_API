**#Домашне завдання. Варіант 2**
Створеня API на FastAPI з БД SQLite, логування у файл і з HTML-сторінкою.

**#як запустити**

```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   fastapi dev main.py
```

- сторінка: http://127.0.0.1:8000/
- документація: http://127.0.0.1:8000/docs
- база створюється сама: файл `activities.db`
- лог пишеться у файл `api.log`

##таблиця ендпоінтів

| Метод  | Адреса                              | Що робить                    | Коди            |
| ------ | ----------------------------------- | ---------------------------- | --------------- |
| get    | /api/activities                     | список; фільтр `?name=`      | 200,422         |
| post   | /api/activities                     | додати активність            | 201,422         |
| get    | /api/activities/{activity_id}       | по id видає активність       | 200,404,422     |
| patch  | /api/activities/{activity_id}/price | змінити ціну активності      | 200,400,404,422 |
| put    | /api/activities/{activity_id}       | повністю замінити активність | 200,404,422     |
| delete | /api/activities/{activity_id}       | видалити активність          | 204,404,422     |
