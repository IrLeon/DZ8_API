"""Домашнє завдання 8, варіант 2: API «Гуртки».

Запуск (з цієї папки):   fastapi dev main.py
Сторінка:                http://127.0.0.1:8000/
Документація:            http://127.0.0.1:8000/docs
"""

from fastapi import FastAPI
from fastapi import Depends  # для роботи з БД
from fastapi import HTTPException   #зупиняє функцію й відправляє відповідь клієнту
import logging  # Логування у файл
from pydantic   import BaseModel, Field    # для створення class - моделі активностей
import sqlite3   # для роботи з БД
from fastapi.responses import FileResponse  #для HTML-сторінка
from pathlib import Path


# ---------- Логування у файл api.log ----------
file_handler = logging.FileHandler("api.log", encoding="utf-8")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s ",
    handlers=[file_handler],
    force=True,
)
logging.getLogger("uvicorn.access").addHandler(file_handler)   # рядки «POST /api/activities 422» теж у файл
logging.getLogger("watchfiles").setLevel(logging.WARNING)      # не писати «changes detected»
log = logging.getLogger("activities")

# ---------- База даних ----------
DB_PATH = Path(__file__).resolve().parent / "activities.db"
conn = sqlite3.connect(DB_PATH)   # один раз при старті: створити таблицю, якщо її ще немає
conn.execute("PRAGMA foreign_keys = ON")
conn.execute("""   
        --Викладачі та локації
CREATE TABLE IF NOT EXISTS activities (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    price_uah       INTEGER NOT NULL,
    days_per_week   INTEGER NOT NULL       
    );
""")
conn.commit()
conn.close()

def get_db():
    db = sqlite3.connect(DB_PATH, check_same_thread=False)
    db.row_factory = sqlite3.Row            # row["title"] замість row[1]
    try:
        yield db
    except sqlite3.Error:
        log.exception("Помилка бази даних")
        raise
    finally:
        db.close()


 # ---------- Моделі (що приходить і що віддаємо) ----------
#- якщо дані не підходять, FastAPI сам відповість кодом **422** і напише, яке поле не так.
class ActivityIn(BaseModel):
    name: str = Field(min_length=1)
    price_uah: int =  Field(ge=0)    
    days_per_week: int =  Field(ge=0, le=7)
    
class Activity(ActivityIn):
    id: int
       
app = FastAPI(title="Активності")


# ---------- Ендпоінти ----------
# Додати активність (POST) і список (GET)
@app.get("/api/activities")  
def list_activities(name: str | None = None,             
            db: sqlite3.Connection = Depends(get_db)) -> list[Activity]: 
    rows = db.execute("SELECT * FROM activities").fetchall() #забирает все оставшиеся строки списком list[sqlite3.Row]
    activities = [Activity(**dict(row)) for row in rows] #Activity(**dict(row))` — перетворити рядок бази на модель (1/0 стануть true/false);
    if name is not None:
        activities = [a for a in activities if a.name == name]   
    log.info("Подивились увесь список активностей")
    return activities

@app.post("/api/activities", status_code=201) #FastAPI у @app.post(...) стандартный код ответа — 200, поэтому явное указание status_code=201 нужно
def add_activity(activity: ActivityIn, 
             db:sqlite3.Connection = Depends(get_db) )->Activity:
    cur= db.execute(
        "INSERT INTO activities (name, price_uah, days_per_week) VALUES (?, ?, ?)",
        (activity.name, activity.price_uah, activity.days_per_week)
    )
    db.commit()
    log.info("Додано активність %s: %s", cur.lastrowid, activity.name)
    return Activity(id=cur.lastrowid, **activity.model_dump())

#Отримаємо одну активність за id, або помилка 404
@app.get("/api/activities/{activity_id}")
def get_activity(activity_id: int,
             db: sqlite3.Connection = Depends(get_db))->Activity:
    row = db.execute("SELECT * FROM activities WHERE id = ?", (activity_id,)).fetchone()
    if row is None:
        log.warning("Активності з id = %s не знайдено", activity_id)
        raise HTTPException(status_code=404, detail = "Активність не знайдено") #зупинити ендпоінт і відповісти кодом 404 «не знайдено»
    return Activity(**dict(row))

#Змінити ціну активності (PATCH)
@app.patch("/api/activities/{activity_id}/price")  
def update_activity_price (activity_id: int,
                           new_price: int,
             db: sqlite3.Connection = Depends(get_db))-> Activity:
    if new_price<0:
        log.warning("Некоректна ціна %s для активності id = %s", new_price, activity_id,)
        raise HTTPException(status_code=400, detail="Ціна не може бути від'ємною")
    activity = get_activity(activity_id, db)    # немає такої → 404       
    db.execute("UPDATE activities SET price_uah = ?  WHERE id = ?", (new_price, activity_id))
    db.commit()
    log.info("Ціна %s активності змінена на %s", activity_id, new_price)
    activity.price_uah = new_price
    return activity
    
    #замінюємо запис повністю
@app.put("/api/activities/{activity_id}") 
def update_activity(activity_id: int,
                activity: ActivityIn, 
                db:sqlite3.Connection = Depends(get_db) )->Activity:
    get_activity(activity_id, db)    # немає такої → 404
    db.execute(
        "UPDATE activities SET name = ?, price_uah = ?, days_per_week = ? WHERE id = ?",
        (activity.name, activity.price_uah, activity.days_per_week, activity_id)
    )
    db.commit()
    log.info("Змінено активність %s", activity_id)
    return Activity(id=activity_id, **activity.model_dump())

#видаляємо запис
@app.delete("/api/activities/{activity_id}", status_code=204) 
def delete_activity(activity_id: int, 
             db:sqlite3.Connection = Depends(get_db) ):
    activity = get_activity(activity_id, db)    # немає такої → 404
    
    db.execute(
        "DELETE FROM activities WHERE id = ?",(activity_id, )
    )
    db.commit()
    log.info("Видалено активність id = %s: %s", activity_id,activity.name)

# ---------- HTML-сторінка ----------
@app.get("/", include_in_schema=False) #не показувати цей ендпоінт у /docs.
def index():
    return FileResponse("index.html")
